# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools>=4.65.0", "pillow>=12.3.0"]
# ///
"""Render cover.svg to a PNG using ImageMagick, and report ink widths for each text.

Not a general SVG renderer -- just enough to preview what cover.py produces:
rect, circle, a straight-line path (the rule), and text with letter-spacing
and text-anchor="middle". ImageMagick's own SVG delegate (MSVG, since librsvg
isn't installed) has no usable font database and no letter-spacing support, so
this parses cover.svg itself and re-emits it as an MVG script, using PIL only
to read glyph advance widths from the same static Inter instances ImageMagick
draws with -- ImageMagick does the actual rasterizing. The static instances
are cut from the installed Inter variable font on first run and cached under
fonts/.
"""

import os
import re
import subprocess
import xml.etree.ElementTree as ET

from fontTools.varLib import instancer
from fontTools.ttLib import TTFont
from PIL import ImageFont

SOURCE_VARIABLE_FONT = os.path.expanduser(
    "~/Library/Fonts/Inter-VariableFont_opsz,wght.ttf"
)
FONTS_DIR = os.path.join(os.path.dirname(__file__), "fonts")
FONTS = {
    200: os.path.join(FONTS_DIR, "Inter-ExtraLight.ttf"),
    700: os.path.join(FONTS_DIR, "Inter-Bold.ttf"),
}


def _ensure_static_fonts() -> None:
    os.makedirs(FONTS_DIR, exist_ok=True)
    for weight, path in FONTS.items():
        if os.path.exists(path):
            continue
        font = TTFont(SOURCE_VARIABLE_FONT)
        instancer.instantiateVariableFont(
            font, {"opsz": 32, "wght": weight}, inplace=True
        )
        font.save(path)


def _font(size: float, weight: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTS[int(weight)], size)


def _mvg_str(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "\\'")


def _text_mvg(elem) -> tuple[str, float, float]:
    text = elem.text or ""
    x = float(elem.get("x"))
    y = float(elem.get("y"))
    size = float(elem.get("font-size"))
    weight = float(elem.get("font-weight", "400"))
    spacing = float(elem.get("letter-spacing", "0"))
    anchor = elem.get("text-anchor", "start")
    baseline = elem.get("dominant-baseline", "alphabetic")
    fill = elem.get("fill", "#000000")

    font = _font(size, weight)
    if baseline == "hanging":
        ascent, _descent = font.getmetrics()
        y += ascent

    widths = [font.getlength(ch) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)

    start_x = x - total / 2 if anchor == "middle" else x

    lines = [f"fill '{fill}'", f"font '{FONTS[int(weight)]}'", f"font-size {size}"]
    cursor = start_x
    for ch, w in zip(text, widths):
        lines.append(f"text {cursor:.3f},{y:.3f} '{_mvg_str(ch)}'")
        cursor += w + spacing

    return "\n".join(lines), start_x, start_x + total


def render(svg_path: str, png_path: str) -> dict:
    _ensure_static_fonts()
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb = [float(v) for v in root.get("viewBox").split()]
    w, h = int(vb[2]), int(vb[3])

    mvg = ["push graphic-context"]
    text_extents = {}

    for elem in root:
        tag = elem.tag.split("}")[-1]
        if tag == "rect":
            x, y = float(elem.get("x")), float(elem.get("y"))
            rw, rh = float(elem.get("width")), float(elem.get("height"))
            mvg.append(f"fill '{elem.get('fill', '#ffffff')}'")
            mvg.append(f"rectangle {x},{y} {x + rw},{y + rh}")
        elif tag == "circle":
            cx, cy, r = (float(elem.get(k)) for k in ("cx", "cy", "r"))
            mvg.append(f"fill '{elem.get('fill', '#000000')}'")
            mvg.append(f"circle {cx},{cy} {cx + r},{cy}")
        elif tag == "path":
            d = elem.get("d")
            if "Q" in d or "C" in d:  # a filled bezier shape; MVG reads SVG path syntax
                mvg.append(f"fill '{elem.get('fill', '#000000')}'")
                if elem.get("stroke"):
                    mvg.append(f"stroke '{elem.get('stroke')}'")
                    mvg.append(f"stroke-width {elem.get('stroke-width', '1')}")
                mvg.append(f"path '{d}'")
                mvg.append("stroke none")
                continue
            nums = [float(n) for n in re.findall(r"-?\d+\.?\d*", d)]
            x1, y1, x2, y2 = nums
            mvg.append("fill none")
            mvg.append(f"stroke '{elem.get('stroke', '#000000')}'")
            mvg.append(f"stroke-width {elem.get('stroke-width', '1')}")
            mvg.append(f"line {x1},{y1} {x2},{y2}")
            mvg.append("stroke none")
        elif tag == "text":
            block, left, right = _text_mvg(elem)
            mvg.append(block)
            text_extents[elem.text] = (left, right, right - left)

    mvg.append("pop graphic-context")
    script = "\n".join(mvg)

    subprocess.run(
        ["magick", "-size", f"{w}x{h}", "mvg:-", png_path],
        input=script,
        text=True,
        check=True,
    )
    return text_extents


if __name__ == "__main__":
    import sys

    svg_in = sys.argv[1] if len(sys.argv) > 1 else "cover.svg"
    png_out = sys.argv[2] if len(sys.argv) > 2 else "cover_preview.png"
    extents = render(svg_in, png_out)
    print(f"wrote {png_out}")
    for text, (left, right, width) in extents.items():
        print(f"  {text!r}: left={left:.2f} right={right:.2f} width={width:.2f}")
