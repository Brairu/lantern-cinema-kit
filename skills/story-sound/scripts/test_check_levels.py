"""Tests of check_levels.py, with tones made by FFmpeg. python test_check_levels.py"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_levels as C


def tone(folder, name, db, seconds):
    f = Path(folder) / name
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=997:duration={seconds}:sample_rate=48000",
                    "-af", f"volume={db + 18.06}dB,pan=stereo|c0=c0|c1=c0", "-c:a", "pcm_s24le", str(f)], check=True)      # FFmpeg's sine peaks at -18.06 dBFS
    return str(f)


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tmp = tempfile.TemporaryDirectory(); cls.d = cls.tmp.name
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_known_tone(self):
        """a 997 Hz tone at -20 dBFS in both channels reads -20 LUFS (EBU Tech 3341)"""
        m = C.measure(tone(self.d, "a.wav", -20, 5))
        self.assertAlmostEqual(m["whole"], -20, delta=.3); self.assertAlmostEqual(m["moment"], -20, delta=.3); self.assertAlmostEqual(m["peak"], -20, delta=.3)
        self.assertAlmostEqual(m["length"], 5, delta=.2)
    def test_short_sound_is_measured(self):
        m = C.measure(tone(self.d, "s.wav", -20, .15)); self.assertIsNone(m["whole"]); self.assertGreater(m["moment"], -30)
    def test_finds_the_loud_one(self):
        s = {n: C.measure(tone(self.d, n, db, 1)) for n, db in (("1.wav", -24), ("2.wav", -23), ("3.wav", -24), ("door.wav", -12))}
        rows, good = C.judge(s); out = [(n, g) for n, _, g, w in rows if w]
        self.assertFalse(good); self.assertEqual([n for n, _ in out], ["door.wav"]); self.assertAlmostEqual(out[0][1], -11.5, delta=.4)
    def test_even_group_passes(self):
        s = {n: C.measure(tone(self.d, n, db, 1)) for n, db in (("x.wav", -20), ("y.wav", -21))}; self.assertTrue(C.judge(s)[1])
    def test_target_and_peak(self):
        s = {"m.wav": C.measure(tone(self.d, "m.wav", -20, 5))}; rows, good = C.judge(s, target=-14)
        self.assertFalse(good); self.assertIn("below the target", rows[0][3][0]); self.assertAlmostEqual(rows[0][2], 6, delta=.3)
        self.assertIn("peak too high", " ".join(C.judge({"h": C.measure(tone(self.d, "h.wav", -.3, 4))})[0][0][3]))
    def test_warns_before_distorting(self):
        s = {"q": {"length": 1, "moment": -30.0, "whole": None, "peak": -4.0}, "r": {"length": 1, "moment": -18.0, "whole": None, "peak": -6.0}, "t": {"length": 1, "moment": -18.0, "whole": None, "peak": -6.0}}
        self.assertIn("lower the others", " ".join(C.judge(s)[0][0][3]))
    def test_silence_and_bad_file(self):
        self.assertEqual(C.judge({"z": C.measure(tone(self.d, "z.wav", -110, 1))})[0][0][3], ["silent"])
        bad = Path(self.d) / "bad.wav"; bad.write_text("not audio")
        with self.assertRaises(ValueError): C.measure(bad)


if __name__ == "__main__": unittest.main()
