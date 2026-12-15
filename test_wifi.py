import unittest
from unittest.mock import patch, MagicMock
import wireless

class Wifi(unittest.TestCase):
    def test_address(self):
        self.assertEqual(wireless.endpoint("10.0.0.0/24 dev wlan0 src 10.0.0.8"),"10.0.0.8:5555")
        for value in ("", "src 127.0.0.1","src 8.8.8.8"):
            with self.assertRaises(ValueError):
                wireless.endpoint(value)

    def test_args(self):
        cmd = wireless.args_for("10.0.0.8:5555",3,"Physical size: 2880x1600")
        self.assertIn("--no-control",cmd)
        self.assertIn("--serial=10.0.0.8:5555",cmd)
        self.assertIn("--crop=1280:720:80:440",cmd)

        right = wireless.args_for("10.0.0.8:5555",4,"Physical size: 2880x1600")
        self.assertIn("--crop=1280:720:1520:440",right)
        full = wireless.args_for("10.0.0.8:5555",0,"Physical size: 2880x1600")
        self.assertFalse(any(arg.startswith("--crop") for arg in full))

    def test_rates(self):
        for fps, limit, bitrate in [(60,1280,"10M"),(30,1600,"6M")]:
            cmd = wireless.args_for("10.0.0.8:5555",3,"Physical size: 2880x1600",fps)
            self.assertIn(f"--max-fps={fps}", cmd)
            self.assertIn(f"--max-size={limit}", cmd)
            self.assertIn(f"--video-bit-rate={bitrate}", cmd)
            self.assertIn("--print-fps", cmd)
        with self.assertRaises(ValueError):
            wireless.args_for("10.0.0.8:5555",0,"",72)

    def test_counter(self):
        proc = MagicMock()
        proc.stdout = ["INFO: FPS counter started", "INFO: 54 fps (+2 frames skipped)"]
        proc.wait.return_value = 0
        with patch.object(wireless.subprocess,"Popen") as start, patch.object(wireless,"log") as log:
            start.return_value.__enter__.return_value = proc
            self.assertEqual(wireless.mirror(["scrcpy"],60),0)
            log.assert_called_once_with("Wi-Fi   •   54 FPS   /   Target 60 FPS (+2 frames skipped)")

    def test_restore(self):
        with patch.object(wireless,"adb",side_effect=["serial","monterey","src 10.0.0.8","Physical size: 2880x1600","","","connected to 10.0.0.8:5555","serial","serial","",""]) as adb, patch.object(wireless,"mirror",return_value=0), patch.object(wireless,"log"):
            wireless.run("serial",1)
            self.assertIn(("-s","10.0.0.8:5555","usb"),[c.args for c in adb.call_args_list])
