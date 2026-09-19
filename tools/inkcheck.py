#!/usr/bin/env python3
"""Check a PDF for ink no achromatic palette can account for.

The `bw` edition is black and white by construction: the palette in helpers.typ is
`luma()` throughout, and tools/grayimages.py desaturates the figures. Both of those
are upstream promises, and upstream promises are exactly what a release should not
take on trust -- so this asks the finished PDF instead.

It is the only check in the build that reads an *artifact* rather than a source, and
that is the point. It catches what the source-level machinery cannot:

  * a color a desaturator does not know how to fold -- `fill="blue"` or `hsl(...)`
    in a hand-edited SVG, which grayscale_svg passes through untouched
  * a raster that never reached ImageMagick, or reached it and failed -- including
    one baked into an SVG, which gray_embedded_rasters (common.py) folds in
  * a figure added to a raw Typst block with a path outside chapters/images/
  * bookly, or a Typst update, drawing its own chrome in a color the palette was
    never asked about

One thing it deliberately does not catch: a color emoji. A codepoint the prose's
own font has no outline for -- an emoji, almost always -- falls back to a system
color font, and Typst embeds that glyph as a Type3 font whose CharProcs place a
raster (see glyph_images). That is font substitution happening at compile time,
invisible to every source-level check: chapters/*.md looks the same whether the
character is "x" or an emoji, and no desaturator can be pointed at a font. This
check exempts exactly that shape -- an image reachable only through a Type3
font's glyphs -- and nothing else, so a genuine color figure the same size still
fails.

Two things are inspected, because color reaches a PDF two ways:

  operators   `r g b rg` and friends in the content streams -- vector ink, which is
              what a diagram, a rule or a heading is made of. Gray means the three
              components are equal (and for CMYK, that only K is set).
  images      every image XObject's colorspace. A photograph's pixels are not in the
              content stream, so a color JPEG is invisible to the operator scan: it
              shows up here as DeviceRGB, or as an ICC profile with three components.

    tools/inkcheck.py                       # out/<book>-bw.pdf
    tools/inkcheck.py out/other.pdf ...

Exit status is 0 when the file is achromatic and 1 when it is not, so it can gate a
release. `./build.sh release` runs it last, after the editions are built.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT_DIR, SLUG, show  # noqa: E402

# 1/255 is one step of an 8-bit channel. Rounding a gray through a PDF's decimal
# form can move a component by less than that; a color anyone can see moves it by
# much more. So the threshold sits just under one step: tight enough that #4a4a4b
# is reported, loose enough that 0.431 0.431 0.4313 is not.
TOLERANCE = 1 / 255

# The specific shape of a color-setting operator: three or four numbers and the
# operator itself. Deliberately narrow -- a compressed font program is bytes, and
# this pattern asks for decimal literals in exactly the order a color takes.
RGB_OP = re.compile(rb"([\d.]+) ([\d.]+) ([\d.]+) (rg|RG|scn|SCN)")
CMYK_OP = re.compile(rb"([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) (k|K)")

STREAM = re.compile(rb"stream\r?\n(.*?)endstream", re.S)
OBJECT = re.compile(rb"(?<![0-9])(\d+)\s+0\s+obj\b(.*?)(?:endobj|stream)", re.S)
IMAGE_DICT = re.compile(rb"/Subtype\s*/Image")
TYPE3_DICT = re.compile(rb"/Subtype\s*/Type3")
COLORSPACE = re.compile(rb"/ColorSpace\s*(/[A-Za-z0-9]+|\[[^\]]*\]|\d+\s+0\s+R)")
ICC_COMPONENTS = re.compile(rb"/N\s*(\d+)")
INDIRECT = re.compile(rb"^(\d+)\s+0\s+R$")

# A Type3 font's glyphs are drawn by a content stream (its CharProcs), which reaches
# a raster the same way any content stream does: name a resource, `Do` it. Chasing
# an emoji glyph down to its image is that lookup, walked backwards -- the font's
# own /Resources, then every /XObject it names, recursing through any that turn out
# to be a Form (another resources dict, another round of names) rather than the
# Image glyph_images is actually looking for.
RESOURCES_REF = re.compile(rb"/Resources\s+(\d+\s+0\s+R|<<.*?>>)", re.S)
XOBJECT_DICT = re.compile(rb"/XObject\s*(\d+\s+0\s+R|<<.*?>>)", re.S)
XOBJECT_ENTRY = re.compile(rb"/[A-Za-z0-9]+\s+(\d+)\s+0\s+R")

GRAY_SPACES = (b"/DeviceGray", b"/CalGray", b"/G")
COLOR_SPACES = (b"/DeviceRGB", b"/DeviceCMYK", b"/CalRGB", b"/Lab", b"/RGB", b"/CMYK")


def streams(data):
    """Every stream in the file, inflated when it is deflated."""
    for match in STREAM.finditer(data):
        raw = match.group(1)
        try:
            yield zlib.decompress(raw)
        except zlib.error:
            yield raw  # uncompressed, or a filter we do not speak: scan as-is


def non_gray_ops(stream):
    """The distinct non-gray colors set by operators in one stream."""
    found = set()
    for match in RGB_OP.finditer(stream):
        try:
            r, g, b = (float(match.group(i)) for i in (1, 2, 3))
        except ValueError:
            continue
        if abs(r - g) > TOLERANCE or abs(g - b) > TOLERANCE:
            found.add((round(r, 4), round(g, 4), round(b, 4)))
    for match in CMYK_OP.finditer(stream):
        try:
            c, m, y = (float(match.group(i)) for i in (1, 2, 3))
        except ValueError:
            continue
        # Gray in CMYK is K alone. Any ink in C, M or Y is a plate coming back full.
        if max(c, m, y) > TOLERANCE:
            found.add((round(c, 4), round(m, 4), round(y, 4), round(float(match.group(4)), 4)))
    return found


def objects(data):
    """Object number -> the raw bytes of its dictionary."""
    return {int(m.group(1)): m.group(2) for m in OBJECT.finditer(data)}


def resolve(value, objs, depth=2):
    """Follow `N 0 R` to the object it names, up to `depth` hops."""
    for _ in range(depth):
        match = INDIRECT.match(value.strip())
        if match is None:
            return value
        value = objs.get(int(match.group(1)), b"")
    return value


def glyph_images(objs):
    """Object numbers of every image reachable only through a Type3 font's glyphs.

    Typst wraps a color glyph -- Apple Color Emoji, Noto Color Emoji, whatever a
    system font substitutes for a codepoint the book's own font has no outline
    for -- as a Type3 font whose CharProcs place a Form XObject, which in turn
    places the actual Image. That chain (font -> Resources -> Form -> Resources
    -> Image) is exactly what distinguishes a glyph from a figure: a hand-placed
    photo or diagram is never reached by walking a font's own resources, so
    nothing this walk finds is anything but a character.
    """
    found = set()

    def xobjects_named_in(resources):
        match = XOBJECT_DICT.search(resources)
        if match is None:
            return []
        value = resolve(match.group(1), objs)
        return [int(n) for n in XOBJECT_ENTRY.findall(value)]

    def walk(num, seen):
        if num in seen or num not in objs:
            return
        seen.add(num)
        body = objs[num]
        if IMAGE_DICT.search(body):
            found.add(num)
            return
        # Not an image: if it has its own /Resources -- a Form XObject does --
        # keep following the same lookup one level deeper.
        match = RESOURCES_REF.search(body)
        if match is None:
            return
        for child in xobjects_named_in(resolve(match.group(1), objs)):
            walk(child, seen)

    for body in objs.values():
        if not TYPE3_DICT.search(body):
            continue
        match = RESOURCES_REF.search(body)
        if match is None:
            continue
        for child in xobjects_named_in(resolve(match.group(1), objs)):
            walk(child, set())

    return found


def image_spaces(data):
    """(label, is_gray) for every image XObject whose colorspace can be read.

    A raster that is really a Type3 font's color glyph is skipped, not counted
    as gray: glyph_images says why. Skipped rather than forced gray, so the
    count of images this function reports stays the count of actual figures.
    """
    objs = objects(data)
    exempt = glyph_images(objs)
    spaces = []
    for num, body in objs.items():
        if num in exempt or not IMAGE_DICT.search(body):
            continue
        match = COLORSPACE.search(body)
        if match is None:
            continue
        space = resolve(match.group(1), objs).strip()
        if space.startswith(b"/") and space in GRAY_SPACES:
            spaces.append((space.decode(errors="replace"), True))
            continue
        if space.startswith(b"/") and space in COLOR_SPACES:
            spaces.append((space.decode(errors="replace"), False))
            continue
        # An array: [/ICCBased N 0 R], or [/Indexed base hival lookup].
        if b"/ICCBased" in space:
            profile = resolve(
                space.split(b"/ICCBased", 1)[1].strip(b" []"), objs
            )
            components = ICC_COMPONENTS.search(profile)
            count = int(components.group(1)) if components else 0
            spaces.append((f"ICCBased/{count or '?'}", count == 1))
            continue
        if b"/Indexed" in space:
            # The palette could still be all grays, but nothing here writes one, so
            # it is reported for a human to look at rather than assumed either way.
            spaces.append(("Indexed", False))
            continue
        spaces.append((space.decode(errors="replace")[:40], False))
    return spaces


def inspect(path):
    """Complaints about one PDF; empty when it is achromatic."""
    data = path.read_bytes()
    complaints = []

    colors = set()
    for stream in streams(data):
        colors |= non_gray_ops(stream)
    for color in sorted(colors):
        components = ", ".join(f"{value:.3f}" for value in color)
        kind = "cmyk" if len(color) == 4 else "rgb"
        complaints.append(f"non-gray {kind} ink: ({components})")

    spaces = image_spaces(data)
    for label, is_gray in spaces:
        if not is_gray:
            complaints.append(f"image in a color space: {label}")

    # If the file has images but none could be read, this check is looking at a PDF
    # it does not understand -- objects inside an /ObjStm, most likely -- and saying
    # nothing would be worse than saying so. A Type3 glyph counts as "read" even
    # though image_spaces skips it, since glyph_images is exactly what read it.
    exempt = len(glyph_images(objects(data)))
    declared = len(IMAGE_DICT.findall(data))
    if declared and not spaces and not exempt:
        complaints.append(
            f"{declared} image(s) present but no colorspace could be read; this "
            "check cannot see inside this PDF's object structure and needs updating"
        )
    return complaints, len(spaces), exempt


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "pdfs",
        nargs="*",
        type=Path,
        default=[OUT_DIR / f"{SLUG}-bw.pdf"],
        help=f"PDFs to inspect (default: {show(OUT_DIR / f'{SLUG}-bw.pdf')})",
    )
    args = ap.parse_args()

    failures = 0
    for path in args.pdfs:
        if not path.is_file():
            sys.exit(f"no such file: {show(path)} -- build it first")
        if path.suffix.lower() == ".epub":
            # Worth saying out loud: the EPUB's images are desaturated on the way in
            # by the same code, but its figures stay SVG text rather than becoming
            # PDF ink, so this check has nothing to read. See tools/README.md.
            sys.exit(f"{show(path)} is not a PDF; this check reads PDF ink only")
        complaints, images, exempt = inspect(path)
        for complaint in complaints:
            print(f"error {show(path)}: {complaint}", file=sys.stderr)
        if complaints:
            failures += 1
        else:
            note = f", {exempt} color-emoji glyph(s) exempted" if exempt else ""
            print(f"  ok {show(path)} is achromatic ({images} image(s) checked{note})")

    if failures:
        sys.exit(f"{failures} file(s) carry color")


if __name__ == "__main__":
    main()
