import sys, time, unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import QuestCast, Frames, devices, view_rect

class Tests(unittest.TestCase):
    def test_devices(self):
        data = "List of devices attached\nabc unauthorized\ndef device model:Quest_1\nghi offline\n"
        self.assertEqual(list(devices(data)),[("abc","unauthorized","Android"),("def","device","Quest 1"),("ghi","offline","Android")])

    def test_crops(self):
        for mode in range(5):
            r=view_rect(2880,1600,mode)
            self.assertTrue(r.x()>=0 and r.y()>=0 and r.right()<=2880 and r.bottom()<=1600)
            if mode in (3,4):
                self.assertAlmostEqual(r.width()/r.height(),16/9)

    def test_frames(self):
        f=Frames()
        header=b'P6\n1 1\n255\n'
        self.assertIsNone(f.feed(header[:4]))
        frame=f.feed(header[4:]+b'\xff\0\0'+header+b'\0\xff\0')
        self.assertEqual(frame.pixelColor(0,0).name(),"#00ff00")

    def test_stream(self):
        app=QApplication.instance() or QApplication([])
        win=QuestCast(True)
        win.show()
        try:
            end=time.monotonic()+15
            while getattr(win,'received',0)<4 and time.monotonic()<end:
                QTest.qWait(50)
            self.assertGreaterEqual(win.received,4,win.status.text())
            self.assertEqual(win.screen.picture.width(),960)
            self.assertEqual(win.crop.currentIndex(),3)
            self.assertEqual(win.screen.mode,3)
            self.assertEqual(view_rect(2880,1600,win.screen.mode).getRect(), (80,440,1280,720))
            win.crop.setCurrentIndex(4)
            self.assertEqual(win.screen.mode,4)
            win.fullscreen()
            self.assertTrue(win.isFullScreen())
            win.windowed()
            self.assertFalse(win.isFullScreen())
            win.toggle()
            self.assertFalse(win.active)
            self.assertIsNone(win.screen.picture)
        finally:
            win.close()

if __name__=="__main__":
    unittest.main()
