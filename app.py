#!/usr/bin/env python3
"""Local Quest mirroring via an authorized ADB transport. No network listener."""
import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

from PyQt6.QtCore import QProcess, QRectF, Qt, QTimer
from PyQt6.QtGui import QIcon, QColor, QImage, QPainter, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel,
                             QPushButton, QMessageBox, QVBoxLayout, QWidget)


def devices(output):
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[1] not in ("device", "offline", "unauthorized"):
            continue
        model = next((x[6:].replace("_", " ") for x in fields if x.startswith("model:")), "Android")
        yield fields[0], fields[1], model


class Frames:
    """Parse FFmpeg PPM frames, preserving the original aspect ratio and dropping stale frames."""
    header = re.compile(rb"P6\s+(\d+)\s+(\d+)\s+255\n")

    def __init__(self):
        self.data = bytearray()

    def feed(self, chunk):
        self.data.extend(chunk)
        latest = None
        while self.data:
            match = self.header.match(self.data)
            if not match:
                if len(self.data) > 64:
                    raise ValueError("Invalid video header")
                break
            width, height = map(int, match.groups())
            if not (0 < width <= 1920 and 0 < height <= 1920):
                raise ValueError("Invalid video size")
            end = match.end() + width * height * 3
            if len(self.data) < end:
                break
            latest = (width, height, bytes(self.data[match.end():end]))
            del self.data[:end]
        if latest:
            w, h, pixels = latest
            return QImage(pixels, w, h, w * 3, QImage.Format.Format_RGB888).copy()


def view_rect(w, h, mode):
    if mode == 0:
        return QRectF(0, 0, w, h)
    x = 0 if mode in (1, 3) else w / 2
    if mode <= 2:
        return QRectF(x, 0, w / 2, h)
    width = min(w * 4 / 9, h * 16 / 9)
    height = width * 9 / 16
    return QRectF(x + (w / 2 - width) / 2, (h - height) / 2, width, height)


class Screen(QWidget):
    def __init__(self):
        super().__init__()
        self.picture = None
        self.mode = 0
        self.setMinimumSize(420, 230)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#070b13"))
        if self.picture is None:
            p.setPen(QColor("#748da6"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Your headset view will appear here")
            return
        src = view_rect(self.picture.width(), self.picture.height(), self.mode)
        scale = min(self.width() / src.width(), self.height() / src.height())
        dst = QRectF(0, 0, src.width() * scale, src.height() * scale)
        dst.moveCenter(QRectF(self.rect()).center())
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(dst, self.picture, src)


class QuestCast(QWidget):
    def __init__(self, demo=False):
        super().__init__()
        self.demo = demo
        self.active = False
        self.capture = self.decoder = None
        self.setWindowTitle("Quest Cast")
        self.resize(1190, 660)
        self.setStyleSheet("""
            QWidget {background:#131c2a;color:#ecf4ff;font:15px sans-serif}
            QLabel#title {font-size:21px;font-weight:bold}
            QPushButton,QComboBox {border:1px solid #415470;background:#202f44;border-radius:7px;padding:8px 13px}
            QPushButton:hover {background:#37516f}
            QPushButton#start {background:#52e0bd;color:#071e27;font-weight:bold;border:0}
            QPushButton#start:disabled,QPushButton:disabled,QComboBox:disabled {background:#233044;color:#8192a8}
            QLabel#status {color:#b4cbe0;padding:4px 12px}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.bar = QWidget()
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(15, 13, 15, 13)
        title = QLabel("Quest Cast")
        title.setObjectName("title")
        self.list = QComboBox()
        self.list.setMinimumWidth(180)
        self.refresh = QPushButton("Refresh")
        self.crop = QComboBox()
        self.crop.addItems(["Full view", "Left eye", "Right eye", "Left · 16∶9", "Right · 16∶9"])
        self.rate = QComboBox()
        self.rate.addItem("Wi-Fi 60 FPS", 60)
        self.rate.addItem("Wi-Fi 30 FPS", 30)
        self.rate.setToolTip("Wi-Fi only. Try Left or Right 16∶9 at 60 FPS. Use 30 FPS for slower connections.")
        self.rate.setEnabled(not self.demo)
        self.start = QPushButton("Start cast")
        self.start.setObjectName("start")
        self.wifi = QPushButton("Wi-Fi cast")
        self.wifi.setEnabled(False)
        self.wifi.clicked.connect(self.wireless)
        self.wire = None
        self.full = QPushButton("Fullscreen")
        for item in (title, self.list, self.refresh, self.crop, self.rate, self.full, self.wifi, self.start):
            row.addWidget(item, 1 if item is self.list else 0)
        self.screen = Screen()
        self.status = QLabel("Looking for headsets…")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        layout.addWidget(self.bar)
        layout.addWidget(self.screen, 1)
        layout.addWidget(self.status)
        self.refresh.clicked.connect(self.scan)
        self.start.clicked.connect(self.toggle)
        self.full.clicked.connect(self.fullscreen)
        self.crop.currentIndexChanged.connect(self.change_crop)
        self.crop.setCurrentIndex(3)  # Centered left eye for both USB and Wi-Fi.
        self.list.currentIndexChanged.connect(self.selected)
        for key, action in [("F", self.fullscreen), ("F11", self.fullscreen),
                            ("Escape", self.windowed), ("Ctrl+Q", self.close)]:
            QShortcut(QKeySequence(key), self).activated.connect(action)
        self.probe = QProcess(self)
        self.probe.finished.connect(self.scanned)
        self.probe.errorOccurred.connect(lambda _: self.status.setText("Could not run adb."))
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.scan)
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.check)
        self.start.setEnabled(False)
        if demo:
            self.list.addItem("Demo • test signal", ("demo", "device"))
            self.refresh.setEnabled(False)
            QTimer.singleShot(0, self.toggle)
        elif not shutil.which("adb"):
            self.status.setText("ADB must be on PATH. See ADB Setup on the download page.")
            self.refresh.setEnabled(False)
        else:
            self.scan()
            self.poll.start(3500)

    def change_crop(self, mode):
        self.screen.mode = mode
        self.screen.update()

    def scan(self):
        if not self.active and not self.wire and self.probe.state() == QProcess.ProcessState.NotRunning:
            self.probe.start("adb", ["devices", "-l"])

    def scanned(self, code, _status):
        output = bytes(self.probe.readAllStandardOutput()).decode(errors="replace")
        self.probe.readAllStandardError()
        if self.active or self.wire:
            return
        found = list(devices(output))
        if found == getattr(self, "found", None) and not code:
            return
        self.found = found
        previous = self.list.currentData()
        self.list.clear()
        if code:
            self.status.setText("ADB failed. Check Android platform tools.")
            self.found = None
            self.start.setEnabled(False)
            return
        for serial, state, model in found:
            self.list.addItem(f"{model} · {serial}", (serial, state))
        if not found:
            self.list.addItem("No headset")
        for i, (serial, state, model) in enumerate(found):
            if previous and previous[0] == serial:
                self.list.setCurrentIndex(i)
                break
        self.selected()

    def selected(self):
        item = self.list.currentData()
        state = item[1] if item else ""
        self.start.setEnabled(state == "device")
        self.wifi.setEnabled(state == "device" and not self.demo and not self.wire)
        self.status.setText({"device": "Ready • Local video only   /   F fullscreen   /   Esc return",
                             "unauthorized": "Allow USB debugging inside the headset, then refresh.",
                             "offline": "Headset offline. Wake it and reconnect the cable."}.get(
                                 state, "Connect the Quest with a USB data cable and allow USB debugging."))

    def fullscreen(self):
        if self.isFullScreen():
            self.windowed()
        else:
            self.bar.hide()
            self.status.hide()
            self.showFullScreen()

    def windowed(self):
        if self.isFullScreen():
            self.showNormal()
            self.bar.show()
            self.status.show()

    def toggle(self):
        if self.active:
            self.stop("Cast stopped.")
            return
        item = self.list.currentData()
        if not item or item[1] != "device":
            return
        if not shutil.which("ffmpeg"):
            self.status.setText("USB preview needs FFmpeg on PATH. Wi-Fi cast works without it.")
            return
        self.wifi.setEnabled(False)
        self.active = True
        self.serial = item[0]
        self.list.setEnabled(False)
        self.refresh.setEnabled(False)
        self.start.setText("Stop cast")
        self.stream()

    def stream(self):
        if not self.active:
            return
        self.frames = Frames()
        self.received = 0
        self.began = self.last = time.monotonic()
        self.status.setText("Starting video…")
        cap, dec = QProcess(self), QProcess(self)
        self.capture, self.decoder = cap, dec
        cap.setStandardOutputProcess(dec)
        dec.readyReadStandardOutput.connect(lambda: self.render(dec))
        dec.finished.connect(lambda *_: self.ended(dec))
        for proc in (cap, dec):
            proc.errorOccurred.connect(lambda err, p=proc: self.failed(p, err))
        dec.start("ffmpeg", ["-v", "error", "-threads", "2", "-probesize", "32768",
                 "-analyzeduration", "0", "-flags", "low_delay", "-f", "h264", "-i", "pipe:0",
                 "-vf", "scale=w='min(iw,1600)':h='min(ih,1000)':force_original_aspect_ratio=decrease",
                 "-threads", "1", "-f", "image2pipe", "-vcodec", "ppm", "pipe:1"])
        if self.demo:
            cap.start("ffmpeg", ["-v", "error", "-re", "-f", "lavfi", "-i",
                      "testsrc2=size=960x480:rate=24", "-threads", "1", "-c:v", "libx264",
                      "-preset", "ultrafast", "-tune", "zerolatency", "-f", "h264", "pipe:1"])
        else:
            cap.start("adb", ["-s", self.serial, "exec-out", "screenrecord",
                      "--bit-rate", "6000000", "--output-format=h264", "--time-limit", "180", "-"])
        self.watch.start(1000)

    def render(self, decoder):
        if self.decoder is not decoder:
            return
        try:
            frame = self.frames.feed(bytes(decoder.readAllStandardOutput()))
        except ValueError as exc:
            self.stop(str(exc))
            return
        if frame is None:
            return
        self.last = time.monotonic()
        self.received += 1
        self.screen.picture = frame
        self.screen.update()
        if self.received == 1:
            source = "Demo" if self.demo else "Live"
            self.status.setText(f"{source}   •   {frame.width()} × {frame.height()}   /   Video only   /   F fullscreen   /   Esc return")

    def failed(self, proc, err):
        if proc in (self.capture, self.decoder) and err == QProcess.ProcessError.FailedToStart:
            self.stop("Cannot start " + proc.program())

    def ended(self, decoder):
        if self.decoder is not decoder:
            return
        if self.received and time.monotonic() - self.began >= 170:
            self.clear()
            QTimer.singleShot(200, lambda: self.stream() if self.active and not self.capture else None)
        else:
            detail = bytes(self.capture.readAllStandardError()).decode(errors="replace").strip()
            self.stop(detail[:130] or "Stream ended. Wake the Quest, check debugging permission and try again.")

    def check(self):
        if self.capture and time.monotonic() - self.last > 12:
            self.stop("No video received. Check that the Quest is awake and capture is allowed.")

    def clear(self):
        self.watch.stop()
        processes = (self.capture, self.decoder)
        self.capture = self.decoder = None
        for proc in processes:
            if proc:
                proc.close()
                proc.deleteLater()

    def stop(self, message):
        self.active = False
        self.clear()
        self.screen.picture = None
        self.screen.update()
        self.windowed()
        self.list.setEnabled(True)
        self.refresh.setEnabled(not self.demo)
        self.wifi.setEnabled(not self.demo)
        self.start.setText("Start cast")
        self.status.setText(message)

    def wireless(self):
        item = self.list.currentData()
        if self.active or self.wire or not item or item[1] != "device":
            return
        answer = QMessageBox.question(self, "Start Wi-Fi casting?",
            "Use only on trusted Wi-Fi. This enables ADB on port 5555 on your Quest. "
            "Keep USB connected until video appears and approve debugging if prompted. "
            "Close scrcpy when finished to request USB-only mode.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if answer != QMessageBox.StandardButton.Yes:
            return
        for widget in (self.start, self.list, self.refresh, self.wifi, self.crop, self.rate, self.full):
            widget.setEnabled(False)
        self.wire = QProcess(self)
        self.wire.readyReadStandardOutput.connect(self.wire_status)
        self.wire.finished.connect(self.wire_done)
        self.status.setText("Checking the selected Quest…")
        self.wire.start(sys.executable.replace("pythonw.exe", "python.exe"), [str(Path(__file__).with_name("wireless.py")),
                         item[0], str(self.crop.currentIndex()), "--fps", str(self.rate.currentData()), "--restore-usb"])

    def wire_status(self):
        text = bytes(self.wire.readAllStandardOutput()).decode(errors="replace").strip()
        if text:
            self.status.setText(text.replace("\\n", "  "))

    def wire_done(self, code, _status):
        self.wire_status()
        self.wire.deleteLater()
        self.wire = None
        for widget in (self.list, self.refresh, self.crop, self.rate, self.full):
            widget.setEnabled(True)
        message = self.status.text()
        self.selected()
        self.status.setText(message)
        self.found = None
        self.scan()

    def closeEvent(self, event):
        if self.wire:
            self.status.setText("Close the Wi-Fi viewer first to restore USB mode.")
            event.ignore()
            return
        self.poll.stop()
        self.probe.close()
        self.clear()
        event.accept()


if __name__ == "__main__":
    if os.name == "nt":
        tools = Path(__file__).with_name("tools") / "scrcpy-win64-v3.1"
        if tools.is_dir():
            os.environ["PATH"] = str(tools) + os.pathsep + os.environ.get("PATH", "")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="use a moving local test signal")
    args = parser.parse_args()
    app = QApplication(["quest-cast"])
    app.setApplicationName("quest-cast")
    app.setDesktopFileName("quest-cast")
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("quest-cast.svg"))))
    window = QuestCast(args.demo)
    window.show()
    sys.exit(app.exec())
