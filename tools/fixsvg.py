#!/usr/bin/env python3
"""Optimize the book's SVG figures in place, and refuse the ones that lose something.

A figure reaches this book by hand: a notebook exports an SVG, someone edits it and
places it under chapters/images/. What comes out of matplotlib carries a lot that the
book has no use for -- an RDF metadata block with a timestamp in it, an id on every
group, six decimals of coordinate precision -- and it is the same file every edition
embeds, one way or another: as-is for the color PDF, the print `book` trim and the
color EPUB, and through the achromatic mirror (common.gray_copy) for the `bw` PDF and
the `bw` EPUB. So it is worth scrubbing, and scour does that well.

What scour cannot know is what this book needs kept, which is the whole reason this
wrapper exists rather than a line in a Makefile:

  currentColor    The hand-authored figures draw in `currentColor` deliberately. It
                  is also the one paint common.grayscale_svg leaves alone, which is
                  what makes those figures achromatic for free -- so losing it would
                  be both a color change and a silent one.
  gray-able color Every other paint has to stay in a form grayscale_svg can convert,
                  or the `bw` PDF and the `bw` EPUB get color ink from a figure.
                  inkcheck catches that at release; this catches it at the point the
                  file changes.
  sizes           Text and rules are authored in viewBox units, and the book renders
                  a figure at 90% of its measure. The narrowest of the five editions
                  is the EPUB, at 240pt on a phone. A stroke or a label rounded down
                  here is a hairline that breaks up on press or a label nobody can
                  read on a phone, so no size may change, and what the sizes come to
                  once rendered is reported.
  geometry        And the shapes themselves: the file is rendered before and after
                  and the two are compared pixel for pixel.

A file that fails any of those is left exactly as it was, with the reason named. The
flags this passes are deliberately conservative -- see SCOUR_FLAGS.

    tools/fixsvg.py                             # scrub chapters/images/*.svg
    tools/fixsvg.py --dry-run                   # report, write nothing
    tools/fixsvg.py chapters/images/plot.svg    # just these

Stdlib only, so it runs under the system python with no venv. scour itself is an
external command, like magick and typst: `brew install scour`.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# grayscale_svg is imported rather than described, because the question this asks --
# can the achromatic editions still desaturate this file? -- is only meaningful if it
# is asked of the same code that will do the desaturating.
from common import (  # noqa: E402
    HEX,
    RGB,
    SRC_DIR,
    BuildError,
    show,
)

IMAGE_DIR = SRC_DIR / "images"

# What scour is asked to do, and just as importantly what it is not.
#
#   --remove-metadata       The RDF block matplotlib writes holds a timestamp, so an
#                           unchanged figure re-exported gives a dirty diff.
#   --enable-id-stripping   matplotlib puts an id on every group (`xtick_11`,
#                           `text_4`); the referenced ones are kept.
#   --shorten-ids           Glyph ids like `#DejaVuSans-Bold-2212`, referenced dozens
#                           of times each, become one or two characters.
#
# Left off on purpose, each for a reason this book has:
#
#   --set-precision         Significant digits, not decimals, and scour's default of
#                           5 is where it stops being lossless: measured against a
#                           300ppi render of p_same_vs_bias.svg at the print trim's
#                           figure width, precision 5 moved 66 pixels of 625k
#                           (antialiasing), precision 3 moved 3351, precision 2 moved
#                           6007. The saving between 5 and 3 was 4% of the file.
#   --enable-comment-stripping
#                           A commented-out `<rect>` in a hand-authored figure is the
#                           author's note to themselves, not dead weight.
#   --remove-descriptive-elements
#                           <title> and <desc> are what a screen reader announces.
#   --enable-viewboxing     Rewrites width/height to 100%. Both pipelines size a
#                           figure themselves and read the aspect ratio off the
#                           viewBox, so this would quietly change how figures scale.
#   --indent=none, --no-line-breaks
#                           These files are hand-edited and diffed. One long line is
#                           smaller and unreviewable.
SCOUR_FLAGS = (
    "--remove-metadata",
    "--enable-id-stripping",
    "--shorten-ids",
    "--quiet",
)

# The narrowest the book ever renders a figure. With `#set std.image(width: 90%)` in
# the master the print editions are the wide ones -- 316pt in the 7x10 trim, 389pt on
# Letter -- and the EPUB becomes the worst case, because `figure img` there is
# max-width: 100% of whatever column the reader gives it: a 320px phone is 240pt, in
# either of its own two variants. So one number still covers all five editions, it is
# just no longer the 7x10 that sets it. Raising the master's width does not move this
# floor; only re-exporting a plot with larger fonts does.
FIGURE_PT = 240.0

# Below these, rendered, a figure stops carrying its own information: 6pt is the
# floor for a label somebody has to read, and a rule under 0.3pt is a hairline that
# breaks up on press and disappears on a low-DPI screen.
MIN_TEXT_PT = 6.0
MIN_STROKE_PT = 0.3

VIEWBOX = re.compile(
    r'viewBox\s*=\s*"\s*([\d.eE+-]+)[,\s]+([\d.eE+-]+)[,\s]+([\d.eE+-]+)[,\s]+([\d.eE+-]+)'
)
FONT_SIZE = re.compile(r'font-size\s*[:=]\s*"?\s*([\d.]+)\s*(px|pt|)')
STROKE_WIDTH = re.compile(r'stroke-width\s*[:=]\s*"?\s*([\d.]+)')

# Text that matplotlib drew as outlines rather than <text>: a group scaled by
# `scale(s -s)` holding <use>s of glyph paths that each carry FreeType's 26.6 fixed
# point scale, 1/64. The glyphs come out of FreeType at 100 pixels per em, so `s`
# times 100 is the em in viewBox units -- 0.15 is a 15-unit em, which the glyph
# advances in the file confirm (a DejaVu digit advances 0.636em, and the file steps
# 63.6 units). Without that 1/64 marker the convention is something else and no size
# is claimed for it.
#
# Both patterns tolerate a missing leading zero, because scour strips it: `scale(.15
# -.15)`. The backreference still holds, since it matches the text either way.
OUTLINE_EM = re.compile(r"scale\((0?\.[\d]+) -\1\)")
FREETYPE_SCALE = re.compile(r"scale\(\s*0?\.015625\b")
OUTLINE_PPEM = 100.0

# Paints that need no conversion to be achromatic, or that name something else that
# does. Anything outside this and the two color forms grayscale_svg rewrites -- a
# named color, hsl(), rgba(), an 8-digit hex -- would reach the B&W editions in color.
PAINT_KEYWORDS = frozenset(
    "none currentcolor inherit transparent initial unset context-fill context-stroke".split()
)
PAINT_PROPERTIES = (
    "fill", "stroke", "color", "stop-color", "flood-color", "lighting-color",
)
PAINT = re.compile(
    r"\b(" + "|".join(PAINT_PROPERTIES) + r")\s*[:=]\s*\"?\s*([^;\"'>]+)"
)

# How much a number may move and still be the same number. scour writes five
# significant digits, so a viewBox of 640.59125 comes back 640.59 and a stroke of
# 0.123456789 comes back .12346 -- parts per million, and refusing those would refuse
# every scrub there is. A size that changed in a way anyone could see is orders of
# magnitude past this.
SIZE_TOLERANCE = 1e-4

# How much of a render may differ before the change is called a change. Rounding a
# coordinate inside one 300ppi pixel still flips that pixel's antialiasing, so this
# cannot be zero; measured, scour's default precision moves ~0.01% of the pixels and
# a visibly lossy setting moves fifty times that.
RENDER_TOLERANCE = 0.001
RENDER_PPI = 300

# Scouring is run to a fixed point, not once: shortening the ids frees up shorter ids
# still, so a matplotlib export gives up another 1% on a second pass. Without this a
# run would leave a file that the *next* run changes again, and a figure that shows up
# in a diff every time is a figure nobody reads the diff of. Two passes is what these
# files take; the ceiling is so that a pathological one cannot spin.
MAX_PASSES = 3


def viewbox_width(text):
    """The viewBox's width, or None if the file has no usable viewBox."""
    match = VIEWBOX.search(text)
    if match is None:
        return None
    width = float(match.group(3))
    return width if width > 0 else None


def sizes(text):
    """Every authored text size and stroke width, in viewBox units.

    Counted, though nothing compares the counts: a size that stops repeating is a
    duplicate scour folded away. The counts are here because they make the report
    readable when a guard does fire.

    Values are kept exactly as the file writes them. Rounding them here -- which this
    did at four decimal places, once -- hides the very thing the guard looks for,
    since scour's own rounding lands in the fifth significant digit.
    """
    text_units, stroke_units = {}, {}

    def tally(into, value):
        into[value] = into.get(value, 0) + 1

    for value, unit in FONT_SIZE.findall(text):
        # A font-size in pt is a physical size the renderer scales like everything
        # else, and 1pt is 1.333px of user space; anything else is user units.
        tally(text_units, float(value) * (4 / 3) if unit == "pt" else float(value))
    if FREETYPE_SCALE.search(text):
        for scale in OUTLINE_EM.findall(text):
            tally(text_units, float(scale) * OUTLINE_PPEM)
    for value in STROKE_WIDTH.findall(text):
        tally(stroke_units, float(value))
    return text_units, stroke_units


def size_changes(before, after, tolerance=SIZE_TOLERANCE):
    """Sizes in `after` that are not, within rounding, a size the figure already had.

    A relative tolerance for the same reason same_scale has one, and set at the same
    place. scour rewrites a number to five significant digits, so `0.123456789` comes
    back `.12346` -- six parts in a million of a hairline, which no press and no
    screen can tell apart. What this has to catch is a size rounded somewhere that
    matters: 0.28 units to 0.3 is a rule a fifth heavier, and 5.5pt text to 6pt is a
    line of labels that no longer fits where it was measured to fit.
    """
    return [
        value
        for value in sorted(after)
        if not any(
            abs(value - old) <= tolerance * max(abs(value), abs(old)) for old in before
        )
    ]


def paints(text):
    """(currentColor mentions, literal-color mentions) among the paint properties.

    Counted, and compared asymmetrically by the guard, because the two ways the count
    can fall are opposites. Inkscape writes a paint twice -- once as an attribute and
    again inside `style` -- and scour folds the duplicate away; that is a mention lost
    and nothing else. A `currentColor` rewritten to `#000` is a mention lost *and* a
    literal gained, and no render would show it, because currentColor resolves to
    black in both pipelines anyway.
    """
    current, literal = 0, 0
    for _prop, raw in PAINT.findall(text):
        value = raw.strip()
        if value.lower() == "currentcolor":
            current += 1
        elif value.lower() in PAINT_KEYWORDS or value.startswith(("url(", "var(")):
            continue
        elif value:
            literal += 1
    return current, literal


def same_scale(before, after, tolerance=SIZE_TOLERANCE):
    """Whether two viewBox widths describe the same figure.

    Not equality: scour rounds to five significant digits, so 640.59125 comes back
    640.59, which is two parts in a million of a figure a reader holds at arm's
    length. A rescale -- what --enable-viewboxing would do -- is orders of magnitude
    bigger than this.
    """
    if before is None or after is None:
        return before == after
    return abs(before - after) <= tolerance * max(abs(before), abs(after))


def ungrayable_paints(text):
    """Paint values the achromatic editions could not desaturate.

    common.grayscale_svg rewrites `#rgb`, `#rrggbb` and `rgb(r, g, b)` and nothing
    else, so any other way of naming a color would pass through it untouched and put
    ink on a page that has no color plate.
    """
    found = []
    for _prop, raw in PAINT.findall(text):
        value = raw.strip()
        if not value or value.lower() in PAINT_KEYWORDS:
            continue
        if value.startswith("url(") or value.startswith("var("):
            continue
        if HEX.fullmatch(value) or RGB.fullmatch(value):
            continue
        if value not in found:
            found.append(value)
    return found


def readability(text, width_pt=FIGURE_PT):
    """(scale, findings, summary) for a figure rendered `width_pt` wide.

    The scale is what the book does to the file: a 640-unit viewBox in a 245pt slot
    is rendered at 38%, and every size in it with it.

    A zero is not a small size, it is an absent one -- `stroke-width="0"` draws
    nothing on purpose -- so only positive sizes are measured. What is measured is
    what the file *declares*: an element that leaves `stroke-width` at the SVG default
    draws a 1-unit rule that is not counted here, which at these scales is 0.5pt and
    clear of the floor anyway.
    """
    width = viewbox_width(text)
    if width is None:
        return None, ["no viewBox, so nothing can be said about its rendered size"], ""
    scale = width_pt / width
    text_units, stroke_units = sizes(text)
    drawn = sorted(v for v in text_units if v > 0)
    rules = sorted(v for v in stroke_units if v > 0)

    findings, parts = [], []
    if drawn:
        smallest = drawn[0] * scale
        parts.append("text %.1fpt" % smallest)
        if smallest < MIN_TEXT_PT:
            findings.append(
                "smallest text renders at %.1fpt (%g units), under the %.0fpt floor"
                % (smallest, drawn[0], MIN_TEXT_PT)
            )
    if rules:
        thinnest = rules[0] * scale
        parts.append("stroke %.2fpt" % thinnest)
        if thinnest < MIN_STROKE_PT:
            findings.append(
                "thinnest declared rule renders at %.2fpt (%g units), under the "
                "%.1fpt floor" % (thinnest, rules[0], MIN_STROKE_PT)
            )
    return scale, findings, ", ".join(parts)


# A figure with nothing painted behind it renders fine in both PDFs -- Typst's page
# is white regardless of what the figure does -- but an EPUB reader with a dark theme
# shows its own background straight through a transparent SVG, and currentColor text
# and rules, drawn black by both pipelines, disappear into it. None of the book's
# figures have ever had a background rect: what looks like an attempt, in
# p_huck_vs_p_throw_table.svg, is a `<rect fill="#eeeeff">` commented out, exactly the
# author's note --enable-comment-stripping is left off to preserve. This adds a live
# one, painted white so no dark-mode reader shows through, sized to the viewBox so it
# covers exactly the figure and nothing more, and inserted first so everything else
# still lays on top of it.
BACKGROUND_FILL = "#ffffff"

# A rect need not match the viewBox exactly to count as an existing background --
# inside a <defs> or a comment it paints nothing at all, and the one attempt this book
# has on file falls a few units short of two edges. What matters is whether a
# transparent pixel can still reach a reader, so covering nearly all of both axes
# counts as covering the figure.
BACKGROUND_COVERAGE = 0.95

COMMENT = re.compile(r"<!--.*?-->", re.S)
DEFS_BLOCK = re.compile(r"<defs\b[^>]*>.*?</defs\s*>", re.S)
RECT = re.compile(r"<rect\b([^>]*)/?>", re.S)


def _numeric_attr(attrs, name):
    match = re.search(r"\b%s\s*=\s*\"\s*([-+\d.eE]+)" % name, attrs)
    return float(match.group(1)) if match else None


def has_background(text, viewbox):
    """Whether some already-visible <rect> paints behind the whole viewBox.

    Checked outside any <defs> or comment, since neither one puts a pixel on the
    page -- which is also why matplotlib's own clipPath rects, sharing the axes'
    exact bounds, do not get mistaken for one: they live inside <defs> for exactly
    that reason.
    """
    if viewbox is None:
        return True
    vx, vy, vw, vh = viewbox
    visible = DEFS_BLOCK.sub("", COMMENT.sub("", text))
    for match in RECT.finditer(visible):
        attrs = match.group(1)
        fill = re.search(r'\bfill\s*=\s*"([^"]*)"', attrs)
        if fill and fill.group(1).strip().lower() in ("none", "transparent"):
            continue
        x = _numeric_attr(attrs, "x") or 0.0
        y = _numeric_attr(attrs, "y") or 0.0
        w = _numeric_attr(attrs, "width")
        h = _numeric_attr(attrs, "height")
        if not w or not h or w <= 0 or h <= 0:
            continue
        cover_x = (min(x + w, vx + vw) - max(x, vx)) / vw
        cover_y = (min(y + h, vy + vh) - max(y, vy)) / vh
        if cover_x >= BACKGROUND_COVERAGE and cover_y >= BACKGROUND_COVERAGE:
            return True
    return False


def ensure_background(text):
    """Add a white background rect the size of the viewBox, if nothing paints one.

    Inserted right after the root <svg> tag, so it is the first thing drawn. The
    viewBox's own numbers are reused exactly as written rather than reformatted
    through float() -- so this cannot itself be the thing that rounds a coordinate.
    """
    match = VIEWBOX.search(text)
    if match is None:
        return text
    x, y, w, h = match.groups()
    if has_background(text, (float(x), float(y), float(w), float(h))):
        return text
    open_tag = re.search(r"<svg\b[^>]*>", text, re.S)
    if open_tag is None:
        return text
    rect = '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
        x, y, w, h, BACKGROUND_FILL,
    )
    return text[: open_tag.end()] + rect + text[open_tag.end() :]


def background_added_safely(original, backed, work, render_check):
    """False if painting the background rect would move a rendered pixel.

    Should never fire -- both pipelines already put a figure on a white page -- but
    this is the one change fixsvg makes that is not a pure optimization, so it gets
    the same render proof the rest of this file insists on rather than an assumption.
    """
    if not render_check:
        return True
    before, after = work / "bg_before.svg", work / "bg_after.svg"
    before.write_text(original, encoding="utf-8")
    after.write_text(backed, encoding="utf-8")
    moved = pixels_differ(before, after, work)
    return moved is None or moved <= RENDER_TOLERANCE


def scour(path, out):
    """Run scour over one file. Raises BuildError with its complaint if it fails."""
    proc = subprocess.run(
        ["scour", "-i", str(path), "-o", str(out), *SCOUR_FLAGS],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise BuildError(f"scour failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return out.read_text(encoding="utf-8")


def render(svg, png, width_pt=FIGURE_PT):
    """Rasterize one SVG at the book's narrowest figure width, via Typst.

    Typst rather than a rasterizer of its own choosing, deliberately: this is the
    renderer three of the four editions actually use, so what it draws is what the
    book gets. False when typst is not installed.
    """
    if shutil.which("typst") is None:
        return False
    probe = png.parent / (png.stem + ".typ")
    probe.write_text(
        "#set page(width: %fpt, height: auto, margin: 0pt)\n"
        '#image("%s", width: %fpt)\n' % (width_pt, svg.resolve().as_posix(), width_pt),
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["typst", "compile", "--root", "/", str(probe), str(png), "--ppi", str(RENDER_PPI)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise BuildError(f"typst could not render it:\n{proc.stderr.strip()}")
    return True


def pixels_differ(before, after, work):
    """Fraction of pixels that changed, or None if it could not be measured.

    None means "not checked" and is reported as such rather than treated as a pass:
    the two tools this needs are the book's own, but a run without them has proved
    less, and saying so is the point.
    """
    if shutil.which("magick") is None:
        return None
    old_png, new_png = work / "before.png", work / "after.png"
    if not (render(before, old_png) and render(after, new_png)):
        return None
    proc = subprocess.run(
        ["magick", "compare", "-metric", "AE", str(old_png), str(new_png), "null:"],
        capture_output=True,
        text=True,
    )
    # compare exits 1 when the images differ, which is not an error here; only a
    # missing metric is. It writes the count to stderr, with a fraction in parens.
    match = re.search(r"([\d.eE+-]+)", proc.stderr.strip())
    if match is None:
        raise BuildError(f"magick compare said nothing measurable:\n{proc.stderr.strip()}")
    differing = float(match.group(1))
    size = subprocess.run(
        ["magick", "identify", "-format", "%w %h", str(old_png)],
        capture_output=True,
        text=True,
    )
    try:
        w, h = (int(v) for v in size.stdout.split())
    except ValueError:
        raise BuildError(f"magick could not size the render: {size.stderr.strip()}")
    return differing / float(w * h)


def guards(original, candidate, work, src, render_check=True):
    """Why the optimized file must not be written, if it must not be.

    The render comparison is the general answer -- if the pixels are the same, the
    figure is the same -- and the three textual checks are here for what a render
    cannot show. A `currentColor` turned into `#000` draws identically. A rule rounded
    from 0.28 to 0.3 moves no pixel at 300ppi but changes what a press lays down. A
    color written in a form the gray mirror cannot parse looks fine until the
    achromatic edition is printed.

    Each is written to allow the things scour legitimately does -- fold a duplicated
    attribute away, drop one left at its default value, round the fifth significant
    digit -- and to catch a change of substance. Anything caught leaves the file
    exactly as it was.
    """
    problems = []

    was_current, was_literal = paints(original)
    now_current, now_literal = paints(candidate)
    if was_current and not now_current:
        problems.append(
            "removed every one of the %d currentColor paints -- those are deliberate, "
            "and they are what makes a figure achromatic without being converted"
            % was_current
        )
    elif now_literal > was_literal:
        problems.append(
            "turned %d paint(s) into literal colors (%d -> %d), which is what a lost "
            "currentColor looks like -- and no render would show it, since "
            "currentColor draws black in both pipelines"
            % (now_literal - was_literal, was_literal, now_literal)
        )

    if not same_scale(viewbox_width(original), viewbox_width(candidate)):
        problems.append(
            "the viewBox width changed (%s -> %s), which rescales the whole figure "
            "and every size in it" % (viewbox_width(original), viewbox_width(candidate))
        )

    old_text, old_stroke = sizes(original)
    new_text, new_stroke = sizes(candidate)
    for what, old, new in (
        ("text size", old_text, new_text),
        ("stroke width", old_stroke, new_stroke),
    ):
        # A value that is *gone* is a duplicate folded away or a default dropped, and
        # the render check speaks to that. A value that is *new* is a size that was
        # rounded somewhere visible, which is the one thing no other check here sees.
        introduced = size_changes(old, new)
        if introduced:
            problems.append(
                "rounded a %s to a value the figure did not have: %s, from %s "
                "(viewBox units)"
                % (what, introduced, sorted(set(old)))
            )

    introduced = [p for p in ungrayable_paints(candidate) if p not in ungrayable_paints(original)]
    if introduced:
        problems.append(
            "introduced paint the achromatic editions cannot desaturate: "
            + ", ".join(introduced)
        )

    if render_check and not problems:
        moved = pixels_differ(src, work / "candidate.svg", work)
        if moved is None:
            print("     -- typst or magick missing, so the render was not compared")
        elif moved > RENDER_TOLERANCE:
            problems.append(
                "the render moved: %.3f%% of pixels differ at %dppi, over the %.1f%% "
                "that rounding explains" % (moved * 100, RENDER_PPI, RENDER_TOLERANCE * 100)
            )
    return problems


def process(src, dry_run=False, render_check=True):
    """Scrub one file, or decline to.

    Returns a dict: `size` and `saved` in bytes, whether a `background_added`, the
    `problems` that held the scour back, the size `findings`, and a one-line `summary`
    of its rendered sizes. A dict rather than a tuple because five positional values
    is how a caller comes to print the new size as the old one.
    """
    original = src.read_text(encoding="utf-8")
    result = {"size": len(original.encode("utf-8")), "saved": 0, "background_added": False}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)

        # Backing the figure is a deliberate addition, not an optimization, so it is
        # decided once here -- proved safe or reverted -- rather than folded into the
        # scour guards below, which exist to catch scour changing something by
        # accident.
        backed = ensure_background(original)
        if backed != original:
            if background_added_safely(original, backed, work, render_check):
                result["background_added"] = True
            else:
                backed = original

        baseline = src
        if result["background_added"]:
            baseline = work / "backed.svg"
            baseline.write_text(backed, encoding="utf-8")

        # To a fixed point, then guarded once -- against `backed`, which is the
        # only comparison that matters no matter how many passes it took to get here.
        candidate, source = backed, baseline
        for number in range(MAX_PASSES):
            step = work / ("pass%d.svg" % number)
            # scour does not always leave a trailing newline, and these are text files
            # in a git tree. Normalized before the next pass reads it back.
            text = scour(source, step).rstrip("\n") + "\n"
            step.write_text(text, encoding="utf-8")
            if len(text.encode("utf-8")) >= len(candidate.encode("utf-8")):
                break
            candidate, source = text, step
        (work / "candidate.svg").write_text(candidate, encoding="utf-8")

        saved = len(backed.encode("utf-8")) - len(candidate.encode("utf-8"))
        if saved <= 0:
            # Nothing to gain, so nothing to risk, and nothing to check either.
            result["problems"] = []
            final = backed
        else:
            result["problems"] = guards(
                backed, candidate, work, baseline, render_check=render_check
            )
            final = backed if result["problems"] else candidate
            result["saved"] = 0 if result["problems"] else saved

        if final != original and not dry_run:
            src.write_text(final, encoding="utf-8")

    _scale, result["findings"], result["summary"] = readability(final)
    # A color the gray mirror cannot convert is reported whether or not scouring put it
    # there. Introducing one is this tool's fault and holds the file back; finding one
    # is the figure's, and is the same kind of news as a label too small to read --
    # true before the run, and nothing a scrub can fix.
    stubborn = ungrayable_paints(final)
    if stubborn:
        result["findings"].append(
            "paint the achromatic editions cannot desaturate: %s -- grayscale_svg "
            "rewrites #rgb, #rrggbb and rgb(...) and nothing else, so this reaches the "
            "bw PDF and the bw EPUB in color" % ", ".join(stubborn)
        )
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sources", nargs="*", type=Path, help=f"default: {show(IMAGE_DIR)}/*.svg")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="report what would change and write nothing; exit 1 if there is work",
    )
    ap.add_argument(
        "--no-render-check",
        action="store_true",
        help="skip the before/after raster comparison (which needs typst and magick)",
    )
    args = ap.parse_args()

    if shutil.which("scour") is None:
        sys.exit(
            "scour not found on PATH -- install it with `brew install scour`\n"
            "It is not needed to build the book, only to scrub a figure."
        )

    sources = [p.resolve() for p in args.sources] or sorted(IMAGE_DIR.glob("*.svg"))
    if not sources:
        sys.exit(f"no SVGs found under {show(IMAGE_DIR)}")

    total, changed, refused, flagged, backed = 0, 0, 0, 0, 0
    for src in sources:
        if not src.is_file():
            sys.exit(f"no such file: {show(src)}")
        try:
            result = process(
                src, dry_run=args.dry_run, render_check=not args.no_render_check
            )
        except BuildError as exc:
            print(f"FAIL {show(src)}: {exc}", file=sys.stderr)
            refused += 1
            continue

        size, saved, added_bg = result["size"], result["saved"], result["background_added"]
        # Background and scour are two independent verdicts on the same file --
        # scour's guards catch what scour did to it, and say nothing about the
        # background this tool decided on its own. A file can gain the rect and
        # still have its scour refused, so each is reported and counted separately
        # rather than one "kept" line hiding that the other happened.
        if added_bg:
            backed += 1
            changed += 1
            verb = "would add" if args.dry_run else "added"
            print(f"  ok {show(src)} -- {verb} a background rect")

        if result["problems"]:
            refused += 1
            print(f"kept {show(src)} -- left alone, because scouring it would have:")
            for problem in result["problems"]:
                print(f"       {problem}")
        elif saved:
            if not added_bg:
                changed += 1
            total += saved
            verb = "would save" if args.dry_run else "saved"
            print(f"  ok {show(src)} -- {verb} {saved:,} of {size:,} bytes ({saved * 100 // size}%)")
        elif not added_bg:
            print(f"  ok {show(src)} -- already scrubbed")

        if result["summary"]:
            print(f"       at {FIGURE_PT:.0f}pt wide, the narrowest edition: {result['summary']}")
        for finding in result["findings"]:
            flagged += 1
            print(f"  !! {show(src)}: {finding}")

    tally = f"{changed} changed, {refused} kept back, {flagged} size finding(s) in {len(sources)} file(s)"
    if backed:
        tally += f"; {backed} background rect(s) added"
    if total:
        tally += f"; {total:,} bytes"
    print(f"\n  {tally}")
    # A size finding is the author's call -- re-export the plot, or widen the figure --
    # so it is reported and does not fail the run. A file held back is different: the
    # tool tried to change something and could not do it safely.
    if refused:
        sys.exit("some files were left alone -- see above")
    if args.dry_run and changed:
        sys.exit("there is work to do")


if __name__ == "__main__":
    main()
