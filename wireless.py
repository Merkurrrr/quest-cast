"""Run a view-only scrcpy session for the selected Quest."""
import argparse
import ipaddress
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

SCRCPY = Path(__file__).resolve().parent / "tools" / (
    "scrcpy-win64-v3.1/scrcpy.exe" if os.name == "nt" else "scrcpy-linux-x86_64-v3.1/scrcpy"
)


def adb(*args):
    return subprocess.check_output(["adb", *args], stderr=subprocess.STDOUT,
                                   timeout=8, text=True).strip()


def endpoint(route):
    found = re.search(r"\bsrc\s+([0-9.]+)", route)
    if not found:
        raise ValueError("Connect your headset to Wi-Fi first.")
    ip = ipaddress.IPv4Address(found[1])
    if not any(ip in ipaddress.ip_network(net) for net in
               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Use a trusted private Wi-Fi network.")
    return f"{ip}:5555"


def args_for(address, mode, size, fps=60):
    if fps not in (30, 60):
        raise ValueError("Choose 30 or 60 FPS.")
    bitrate, limit = ("10M", 1280) if fps == 60 else ("6M", 1600)
    cmd = [str(SCRCPY), "--serial=" + address, "--no-control", "--no-audio",
           f"--max-fps={fps}", f"--max-size={limit}", f"--video-bit-rate={bitrate}", "--print-fps",
           "--window-title=Quest Cast  |  Wi-Fi"]
    match = re.search(r"Physical size:\s*(\d+)x(\d+)", size)
    if mode and match:
        width, height = map(int, match.groups())
        if width > height * 1.5:
            w, h = width // 2, height
            if mode >= 3:
                # Keep the exact ratio and encoder alignment. Quest 1 gives 1280 x 720.
                units = min(w * 8 // (9 * 256), h // 144)
                if units < 1:
                    raise ValueError("Display too small for a 16:9 crop.")
                w, h = units * 256, units * 144
            x = (width // 2 - w) // 2 + (width // 2 if mode in (2,4) else 0)
            cmd.append(f"--crop={w}:{h}:{x}:{(height-h)//2}")
    return cmd


def log(text):
    if sys.stdout is not None:
        print(text, flush=True)


def mirror(cmd, fps):
    # Line-buffer scrcpy even when the desktop launcher has no console.
    if shutil.which("stdbuf"):
        cmd = ["stdbuf", "-oL", "-eL", *cmd]
    with subprocess.Popen(cmd, env={**os.environ, "ADB": shutil.which("adb")},
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace") as viewer:
        for line in viewer.stdout:
            match = re.search(r"\b(\d+) fps\b(.*)", line)
            if match:
                log(f"Wi-Fi   •   {match[1]} FPS   /   Target {fps} FPS{match[2].rstrip()}")
            elif "ERROR:" in line:
                log(line.strip())
        return viewer.wait()


def run(serial, mode, fps=60, restore_usb=False):
    if not SCRCPY.is_file():
        raise ValueError("Portable scrcpy is missing.")
    def shell(*args):
        return adb("-s", serial, "shell", *args)
    expected = shell("getprop", "ro.serialno")
    if not expected or shell("getprop","ro.product.device") != "monterey":
        raise ValueError("Select the authorized Quest 1 first.")
    address = endpoint(shell("ip","route","show","dev","wlan0"))
    cmd = args_for(address, mode, shell("wm","size"), fps)
    restore = serial == address and restore_usb
    if serial != address:
        if ":" in serial:
            raise ValueError("Reconnect over USB to start wireless casting.")
        restore = shell("getprop", "service.adb.tcp.port") != "5555"
    verified = False
    try:
        if restore and serial != address:
            log("Starting wireless debugging. Keep USB connected…")
            adb("-s",serial,"tcpip","5555")
        for _ in range(10):
            if serial == address or "connected to " in adb("connect",address):
                try:
                    identity = adb("-s",address,"shell","getprop","ro.serialno")
                except subprocess.CalledProcessError:
                    identity = ""
                if identity and identity != expected:
                    raise ValueError("Device identity changed. Check the headset connection.")
                if identity == expected:
                    verified = True
                    break
            time.sleep(.8)
        if not verified:
            raise ValueError("No wireless connection. Check Wi-Fi and the debugging prompt.")
        log("Wi-Fi connected. You can unplug USB. Close the scrcpy window to finish.")
        if mirror(cmd, fps):
            raise ValueError("scrcpy exited early. Retry with Full view and the headset awake.")
    finally:
        if restore:
            try:
                target = address if verified else serial
                if adb("-s",target,"shell","getprop","ro.serialno") != expected:
                    raise ValueError()
                adb("-s",target,"usb")
                log("Wireless debugging stopped. Reconnect USB for the next cast.")
            except (subprocess.SubprocessError,ValueError):
                log("Could not restore USB mode. Restart the Quest to stop wireless debugging.")
        if verified and serial != address:
            try:
                adb("disconnect",address)
            except subprocess.SubprocessError:
                pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial")
    parser.add_argument("mode", type=int, choices=range(5))
    parser.add_argument("--fps", type=int, choices=(30, 60), default=60)
    parser.add_argument("--restore-usb", action="store_true")
    args = parser.parse_args()
    try:
        run(args.serial, args.mode, args.fps, args.restore_usb)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        log(f"Wi-Fi cast failed. {exc}")
        sys.exit(1)
