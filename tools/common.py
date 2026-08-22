#!/usr/bin/env python3
"""What both builders need: pandoc, the book's metadata, and its conventions.

`md2typst.py` and `md2epub.py` read the same markdown and disagree only about what
they write. Everything they have to *agree* about lives here, because the two
things this repository cannot afford are a convention that means one thing in the
PDF and another in the EPUB, and a fact about the book that is stored twice.

    plumbing      the pandoc wrapper and path reporting
    metadata      the book's TOML, read by Typst as well
    front matter  the `---` block at the top of a chapter
    conventions   what counts as a figure, and what counts as a quotation's source
    images        desaturation, which both black-and-white editions need

The conventions are split so that only *detection* is shared and construction
stays with each builder: `figure_parts` finds the image and the captions, and the
Typst side goes on to build a `#figure(...)` while the EPUB side builds a pandoc
`Figure`. Sharing the detection is what keeps the two editions from disagreeing
about which tables are figures; sharing the construction would be nonsense.

Stdlib only, so it runs under the system python with no venv.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The book's file-name stem, and the one place it is written down. The master, the
# identity file and every output are named from it -- `ultimate-treatise.typ`,
# `ultimate-treatise.toml`, `out/ultimate-treatise.epub` -- so renaming the book is
# this line plus `git mv`, not a search across four files that each knew the name.
#
# It is a constant rather than something read out of the TOML because the TOML is
# itself named from it: a title cannot tell you which file to read the title from.
# The two are checked against each other in tools/test.py instead, so a book
# retitled in the TOML and not on disk is a failing test rather than a surprise.
#
# build.sh asks Python for this value rather than restating it, and helpers.typ has
# the one unavoidable copy: Typst's `toml()` needs a literal path.
SLUG = "ultimate-treatise"

SRC_DIR = ROOT / "chapters"
IMAGE_DIR = SRC_DIR / "images"
GRAY_DIR = ROOT / "build" / "images-bw"
OUT_DIR = ROOT / "out"
MASTER = ROOT / f"{SLUG}.typ"
HELPERS = ROOT / "helpers.typ"
BOOK_FILE = ROOT / f"{SLUG}.toml"
EPUB_OUT = OUT_DIR / f"{SLUG}.epub"


class BuildError(Exception):
    pass


def show(path):
    """Path relative to the project root when possible, else absolute."""
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


# =============================================================================
#  Pandoc
# =============================================================================


def pandoc(args, stdin=None):
    """Run pandoc, pass its warnings through, and fail loudly on an error."""
    proc = subprocess.run(
        ["pandoc", *args], input=stdin, capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise BuildError(f"pandoc {' '.join(args)} failed:\n{proc.stderr.strip()}")
    if proc.stderr.strip():
        for line in proc.stderr.strip().split("\n"):
            print(f"  pandoc: {line}", file=sys.stderr)
    return proc.stdout


# =============================================================================
#  Book metadata
# =============================================================================
# The book's identity lives in the TOML named above, which Typst reads with its
# own `toml()` and this reads with the ten lines below. One file, two languages,
# no drift -- the EPUB build used to learn the title and the dedication by
# regexing `#let` lines out of the Typst master.
#
# Deliberately not a TOML parser: flat `key = "value"` only. The system python is
# 3.9 and has no tomllib, and the alternative -- a dependency, a venv, a lockfile
# -- costs more than this file is worth. Same bargain parse_front_matter makes
# about YAML. Anything it cannot read is an error, never a silent default.
BOOK_KEYS = ("title", "subtitle", "author", "dedication", "version")

BOOK_LINE = re.compile(r'^([A-Za-z][A-Za-z0-9_-]*)\s*=\s*"(.*)"$')


def book_meta(path=None):
    """Read the book's TOML into a dict of strings."""
    path = path or BOOK_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise BuildError(f"cannot read {show(path)}: {exc}")

    meta = {}
    for number, line in enumerate(text.split("\n"), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = BOOK_LINE.match(line)
        if not match:
            raise BuildError(
                f'{show(path)}:{number}: not `key = "value"`: {line!r} -- this '
                "reader handles flat quoted strings only"
            )
        key, value = match.group(1), match.group(2)
        if key not in BOOK_KEYS:
            raise BuildError(
                f"{show(path)}:{number}: unknown key {key!r}; the build knows "
                f"only: {', '.join(BOOK_KEYS)}"
            )
        meta[key] = value

    missing = [key for key in BOOK_KEYS if key not in meta]
    if missing:
        raise BuildError(f"{show(path)} is missing: {', '.join(missing)}")
    return meta


# =============================================================================
#  The master's chapter list
# =============================================================================
# The book's table of contents is the run of `#include` lines in
# the master, and its front-matter pages are the `#import` lines.
# Typst cannot loop an include, so that list stays where it is -- but three
# things read it (the EPUB build for its chapter order, the linter for orphaned
# chapters, and anything that asks whether a file is in the book), and one
# pattern is what keeps them agreeing.
#
# Leading whitespace is allowed deliberately: the README tells you to group
# chapters with bookly's `#part(...)`, and an author who indents the includes
# underneath it would otherwise drop those chapters out of the EPUB with nothing
# said. `re.M` and an anchor still rule out an include mentioned inside a comment
# sentence mid-line.
INCLUDE_LINE = re.compile(r'^[ \t]*#include\s+"build/chapters/(.+?)\.typ"', re.M)
IMPORT_LINE = re.compile(r'^[ \t]*#import\s+"build/chapters/(.+?)\.typ"', re.M)


def master_text(path=None):
    path = path or MASTER
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def master_includes(text=None):
    """Chapter stems the master includes, in the order the book reads them."""
    return INCLUDE_LINE.findall(master_text() if text is None else text)


def master_imports(text=None):
    """Chapter stems the master imports -- the front-matter pages, unordered."""
    return set(IMPORT_LINE.findall(master_text() if text is None else text))


def chapter_stem(path, root=None):
    """A chapter's name as the master spells it: 'author-blurb', 'part/1-intro'.

    `root` defaults to chapters/ and is a parameter so a caller working over
    another tree -- a test, mostly -- gets the same answer about it.
    """
    return Path(path).resolve().relative_to(root or SRC_DIR).with_suffix("").as_posix()


# =============================================================================
#  Front matter
# =============================================================================

TRUTHY = {"true", "yes", "on", "1"}
FALSY = {"false", "no", "off", "0"}


def parse_front_matter(text):
    """Split leading `---` fenced front matter off the document.

    Deliberately not full YAML -- flat `key: value` only, which is all the
    chapter metadata needs and avoids a PyYAML dependency.

    Both builders call this, and the EPUB one has to: pandoc's markdown reader
    would otherwise take the block as real YAML metadata, and in-document metadata
    overrides `--metadata-file`, so a chapter with `title:` in it would retitle the
    whole book.
    """
    if not text.startswith("---"):
        return {}, text

    lines = text.split("\n")
    end = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() in ("---", "..."):
            end = i
            break
    if end is None:
        return {}, text

    meta = {}
    for line in lines[1:end]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise BuildError(f"front matter line is not `key: value`: {line!r}")
        key, _, value = line.partition(":")
        value = value.strip().strip("'\"")
        lowered = value.lower()
        if lowered in TRUTHY:
            value = True
        elif lowered in FALSY:
            value = False
        meta[key.strip()] = value

    return meta, "\n".join(lines[end + 1 :])


# =============================================================================
#  AST helpers
# =============================================================================


def str_node(text):
    return {"t": "Str", "c": text}


def slug(text):
    """A label-safe slug: 'p_same_vs_bias' -> 'p-same-vs-bias'."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def table_rows(table):
    """(colspecs, header rows, body rows) of a pandoc Table, as cell block-lists."""
    _attr, _caption, colspecs, thead, tbodies, tfoot = table

    def rows_of(rows):
        # Row = [attr, cells]; Cell = [attr, align, rowspan, colspan, blocks]
        return [[cell[4] for cell in cells] for _rattr, cells in rows]

    header = rows_of(thead[1])
    body = []
    for tbody in tbodies:
        _battr, _rowheads, intermediate, rows = tbody
        body += rows_of(intermediate) + rows_of(rows)
    body += rows_of(tfoot[1])
    return colspecs, header, body


def lone_image(blocks):
    """The Image node, if `blocks` is one paragraph holding nothing but an image."""
    if len(blocks) != 1 or blocks[0].get("t") not in ("Plain", "Para"):
        return None
    inlines = [i for i in blocks[0]["c"] if i.get("t") != "Space"]
    if len(inlines) == 1 and inlines[0].get("t") == "Image":
        return inlines[0]
    return None


def cell_inlines(blocks):
    """Flatten a cell's blocks into one inline run."""
    out = []
    for block in blocks:
        if block.get("t") in ("Plain", "Para"):
            if out:
                out.append(str_node(" "))
            out += block["c"]
    return out


# =============================================================================
#  Figures
# =============================================================================
# A figure is written as a one-column table, so that it still reads as a figure
# in plain markdown: a viewer draws the header as a title, the image beneath it,
# and the last row as the caption.
#
#   | Always call "same"                                |
#   |:-------------------------------------------------:|
#   | ![](images/p_same_vs_bias.svg)                    |
#   | Calling "same" is always in your favor. ...       |
#
# The header becomes the short caption bookly shows in the figure list, and the
# remaining row the long caption under the figure. Ordinary one-column tables are
# left alone -- the shape only counts as a figure when one of its rows holds
# nothing but an image.


def figure_parts(table):
    """(image node, short-caption blocks, long-caption blocks), or None.

    The shared half of the figure convention: which tables are figures, and which
    row is which. What each builder makes of the answer is its own business.
    """
    colspecs, header, body = table_rows(table)
    if len(colspecs) != 1:
        return None

    image, short_blocks, long_blocks = None, [], []

    # A pipe table's first row is always the header, so when the author writes no
    # title row the image itself lands there. That case has no short caption and
    # every other row is the long one.
    in_header = False
    for cells in header:
        blocks = cells[0] if cells else []
        found = lone_image(blocks)
        if found is not None and image is None:
            image, in_header = found, True
        else:
            short_blocks += blocks

    for cells in body:
        blocks = cells[0] if cells else []
        found = lone_image(blocks)
        if found is not None and image is None:
            image = found
        else:
            long_blocks += blocks

    if image is None:
        return None
    if in_header:
        long_blocks = short_blocks + long_blocks
        short_blocks = []
    return image, short_blocks, long_blocks


# =============================================================================
#  Attributed quotes
# =============================================================================
# A blockquote whose last paragraph is a dash and a name is a quotation with a
# source:
#
#   > We read the zone chapter at halftime and broke the press.
#   >
#   > --- Dana Iyer, captain, Portland Squall
#
# Markdown has no syntax for an attribution, so pandoc can only leave that line
# inside the quote as one more paragraph of prose. Typst's `quote` has a slot for
# it and HTML has a div, so both builders lift it out -- and they have to find the
# same line in the same place, which is why the rule lives here.
#
# The dash is written `---` or `--`, ASCII like the rest of the typography. The
# real glyphs are accepted too, for a line pasted in from somewhere that curls
# its own.
ATTRIBUTION_DASHES = ("---", "--", "—", "–")


def split_attribution(blocks):
    """(body blocks, attribution inlines) of a blockquote; None if unattributed."""
    if len(blocks) < 2:
        return None  # a quotation is required; a lone source is not one
    last = blocks[-1]
    if last.get("t") not in ("Para", "Plain"):
        return None
    inlines = last["c"]
    # The dash has to be a token of its own: `-- 20 yards` opens a paragraph the
    # same way, and an em dash mid-sentence is not an attribution either.
    if not inlines or inlines[0].get("t") != "Str":
        return None
    if inlines[0]["c"] not in ATTRIBUTION_DASHES:
        return None
    source = inlines[1:]
    if source and source[0].get("t") == "Space":
        source = source[1:]
    if not source:
        return None  # a bare dash is punctuation, not a name
    return blocks[:-1], source


# =============================================================================
#  Images
# =============================================================================
# Two editions of this book are black and white -- the `bw` PDF and the EPUB --
# and a figure is the one thing on the page the palette cannot reach. A
# matplotlib plot comes out in matplotlib's blues, and a blue line in an
# otherwise achromatic PDF puts a color plate back on the press for one figure.
#
# So the images are desaturated on the way in, by whichever route the edition
# takes: tools/grayimages.py mirrors chapters/images/ into build/images-bw/ for
# the `bw` PDF, and md2epub.py desaturates into its own media tree. Both call
# gray_copy below, so the two editions cannot disagree about what gray means.
#
# Vectors are rewritten here: an SVG is text, and relative luminance is four
# lines of arithmetic. A raster is not, so `magick -colorspace Gray` does it --
# ImageMagick is a documented dependency (README, "Installing"). When it is not
# installed the file is copied through and the build says so once, rather than a
# color photograph reaching a black-and-white book in silence.

HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
RGB = re.compile(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)")

VECTOR = ".svg"

_warned_no_magick = False


def luma(r, g, b):
    """sRGB relative luminance, rounded to a byte."""
    return round(0.2126 * r + 0.7152 * g + 0.0722 * b)


def grayscale_svg(text):
    """Desaturate every hex and rgb() color in an SVG."""

    def hex_sub(match):
        digits = match.group(1)
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        r, g, b = (int(digits[i : i + 2], 16) for i in (0, 2, 4))
        value = luma(r, g, b)
        return f"#{value:02x}{value:02x}{value:02x}"

    def rgb_sub(match):
        value = luma(*(int(v) for v in match.groups()))
        return f"rgb({value}, {value}, {value})"

    return RGB.sub(rgb_sub, HEX.sub(hex_sub, text))


def gray_raster(src, dest):
    """Desaturate a raster with ImageMagick. False if it is not installed.

    `-colorspace Gray` converts the pixels rather than tagging a profile, so the
    result is gray to anything that reads it -- Typst embedding the JPEG, or an
    EPUB reader on a screen that has never heard of a color plate.
    """
    global _warned_no_magick
    if shutil.which("magick") is None:
        if not _warned_no_magick:
            _warned_no_magick = True
            print(
                f"  warning: magick not found, so rasters stay in color: "
                f"{show(src)}\n"
                "           install it with `brew install imagemagick`",
                file=sys.stderr,
            )
        return False
    proc = subprocess.run(
        ["magick", str(src), "-colorspace", "Gray", str(dest)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise BuildError(f"magick failed on {show(src)}:\n{proc.stderr.strip()}")
    return True


def gray_copy(src, dest):
    """Write a black-and-white copy of one image; True if it was desaturated.

    The caller gets the answer rather than a warning, because what to do about a
    file that could not be converted differs: the EPUB build reports it per
    image, the mirror counts them.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() == VECTOR:
        dest.write_text(grayscale_svg(src.read_text(encoding="utf-8")), encoding="utf-8")
        return True
    if gray_raster(src, dest):
        return True
    shutil.copy2(src, dest)
    return False
