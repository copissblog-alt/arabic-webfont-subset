import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
import subset as S  # noqa: E402
from fontTools import subset as ft  # noqa: E402

FONT = os.path.join(HERE, "fonts", "IBMPlexSansArabic-Regular.ttf")


class SubsetTest(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(ROOT, "subset.py"), f"{FONT}:400", "--family", "Plex",
                                "--out", d, "--url", "/f/", "--check"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("joining check: identical", r.stdout)
            ar = os.path.getsize(os.path.join(d, "plex-ar-400.woff2"))
            self.assertLess(ar, os.path.getsize(FONT) * 0.25)          # at least 75% smaller
            css = open(os.path.join(d, "fonts.css")).read()
            self.assertIn('src: url("/f/plex-ar-400.woff2") format("woff2")', css)
            self.assertIn("font-display: swap", css)
            self.assertIn("unicode-range: U+0041-005A", css)              # Latin file: letters only
            self.assertIn('rel="preload" href="/f/plex-ar-400.woff2"', r.stdout)

    def test_check_catches_missing_layout_features(self):
        """Negative control: a subset without OpenType features must NOT look identical."""
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.ttf")
            opt = ft.Options()
            opt.layout_features = []
            f = ft.load_font(FONT, opt)
            s = ft.Subsetter(opt)
            s.populate(unicodes=S.parse_ranges(S.ARABIC))
            s.subset(f)
            ft.save_font(f, bad, opt)
            self.assertGreater(S.check_same(FONT, bad), 1000)

    def test_ranges(self):
        r = S.parse_ranges("U+0600-0602,U+00A0")
        self.assertEqual(r, [0x600, 0x601, 0x602, 0xA0])


if __name__ == "__main__":
    unittest.main()
