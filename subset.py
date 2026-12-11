#!/usr/bin/env python3
"""Arabic web fonts, 10x lighter: WOFF2 + Arabic/Latin subsets + ready CSS.

    python3 subset.py Plex-Regular.ttf:400 Plex-Bold.ttf:700 --family Plex --out fonts/ --check

Writes fonts/<family>-ar-<weight>.woff2, fonts/<family>-latin-<weight>.woff2 and fonts/fonts.css,
and prints the <link rel="preload"> for the regular Arabic file.
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import tempfile

from fontTools import subset
from fontTools.ttLib import TTFont

logging.getLogger("fontTools.subset").setLevel(logging.ERROR)   # "meta NOT subset" noise

# Arabic + extended Arabic + presentation forms + ZWNJ/ZWJ/marks + ASCII digits & punctuation + « » and dashes
ARABIC = "U+0600-06FF,U+0750-077F,U+0870-08FF,U+FB50-FDFF,U+FE70-FEFF,U+200C-200F,U+0020-0040,U+00A0,U+00AB,U+00BB,U+2010-2027"
LATIN = "U+0000-00FF,U+2000-206F,U+20AC,U+2122"
# what CSS unicode-range declares for the Latin file: letters only, so a pure-Arabic page never loads it
LATIN_CSS = "U+0041-005A, U+0061-007A, U+00C0-00FF"

SAMPLE = "إدارة قواعد البيانات «للمبتدئين» ١٢٣ 456 لا لأ مُحَمَّد، والـ ٪"


def parse_ranges(spec: str) -> list[int]:
    out = []
    for part in spec.split(","):
        part = part.strip().upper().removeprefix("U+")
        a, _, b = part.partition("-")
        out.extend(range(int(a, 16), int(b or a, 16) + 1))
    return out


def make(src: str, dst: str, ranges: str, flavor: str | None = "woff2") -> int:
    opt = subset.Options()
    opt.flavor = flavor
    opt.layout_features = ["*"]          # joining, ligatures, marks: without them Arabic falls apart
    opt.name_IDs = ["*"]
    opt.name_languages = ["*"]
    opt.notdef_outline = True
    opt.glyph_names = False
    font = subset.load_font(src, opt)
    s = subset.Subsetter(opt)
    s.populate(unicodes=parse_ranges(ranges))
    s.subset(font)
    subset.save_font(font, dst, opt)
    return os.path.getsize(dst)


def render(font_path: str, text: str):
    from PIL import Image, ImageDraw, ImageFont, features
    if not features.check("raqm"):
        raise RuntimeError("Pillow without raqm cannot shape Arabic; install a Pillow wheel with raqm")
    f = ImageFont.truetype(font_path, 48, layout_engine=ImageFont.Layout.RAQM)
    im = Image.new("L", (1800, 110), 255)
    ImageDraw.Draw(im).text((1780, 20), text, font=f, fill=0, anchor="ra", direction="rtl")
    return im


def check_same(original: str, subset_ttf: str) -> int:
    """Pixels that differ between the original and the subset rendering of SAMPLE."""
    from PIL import ImageChops
    a, b = render(original, SAMPLE), render(subset_ttf, SAMPLE)
    diff = ImageChops.difference(a, b)
    if not diff.getbbox():
        return 0
    return sum(diff.histogram()[1:])


def css(family: str, files: list[tuple[int, str, str]], url: str) -> str:
    blocks = []
    for weight, script, name in files:
        rng = ", ".join(r.strip() for r in ARABIC.split(",")) if script == "ar" else LATIN_CSS
        blocks.append(f"""@font-face {{
  font-family: "{family}";
  src: url("{url}{name}") format("woff2");
  font-weight: {weight};
  font-display: swap;
  unicode-range: {rng};
}}""")
    blocks.append(f'body {{ font-family: "{family}", Tahoma, sans-serif; }}  /* a fallback close in size keeps layout shift low */')
    return "\n".join(blocks) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fonts", nargs="+", help="file.ttf:weight (e.g. Plex-Bold.ttf:700)")
    ap.add_argument("--family", required=True)
    ap.add_argument("--out", default="fonts")
    ap.add_argument("--url", default="/fonts/", help="URL prefix used in the CSS")
    ap.add_argument("--no-latin", action="store_true")
    ap.add_argument("--check", action="store_true", help="render a sample with original and subset, compare pixels")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    slug = a.family.lower().replace(" ", "-")
    files, total_src, total_out, failed = [], 0, 0, False
    print(f"{'file':42} {'bytes':>9}")
    for spec in a.fonts:
        path, _, weight = spec.rpartition(":")
        if not path:
            path, weight = spec, "400"
        weight = int(weight)
        TTFont(path)                                   # fail early on a bad font
        total_src += os.path.getsize(path)
        print(f"{os.path.basename(path):42} {os.path.getsize(path):9,}  (original)")
        for script, ranges in (("ar", ARABIC), ("latin", LATIN)):
            if script == "latin" and a.no_latin:
                continue
            name = f"{slug}-{script}-{weight}.woff2"
            size = make(path, os.path.join(a.out, name), ranges)
            total_out += size if script == "ar" else 0
            files.append((weight, script, name))
            print(f"  {name:40} {size:9,}")
        if a.check:
            with tempfile.TemporaryDirectory() as d:
                t = os.path.join(d, "s.ttf")
                make(path, t, ARABIC, flavor=None)
                diff = check_same(path, t)
                print(f"  joining check: {'identical' if diff == 0 else f'{diff} pixels differ'}")
                failed |= diff != 0
    open(os.path.join(a.out, "fonts.css"), "w").write(css(a.family, files, a.url))
    reg = min(files, key=lambda f: (f[1] != "ar", abs(f[0] - 400)))
    print(f"\nArabic files total {total_out:,} bytes vs {total_src:,} original ({100 - 100 * total_out / total_src:.0f}% smaller)")
    print(f"CSS: {os.path.join(a.out, 'fonts.css')}\nPreload the regular Arabic file only:")
    print(f'<link rel="preload" href="{a.url}{reg[2]}" as="font" type="font/woff2" crossorigin>')
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
