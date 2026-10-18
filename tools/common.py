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

import base64
import difflib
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
# The canonical color edition keeps the bare name, same convention as the PDFs
# (pdf_for in build.sh) -- the achromatic edition is the one that says so.
EPUB_OUT = OUT_DIR / f"{SLUG}.epub"
EPUB_BW_OUT = OUT_DIR / f"{SLUG}-bw.epub"
# The markdown edition: one file, and the figures it points at beside it as
# `images/`, so the pair can be copied anywhere together.
MD_OUT = OUT_DIR / f"{SLUG}.md"
MD_IMAGES_OUT = OUT_DIR / "images"

# The pages the master places by hand rather than includes, and their titles: every
# edition that sets them -- the PDFs, both EPUBs, the markdown -- has to call them
# the same thing. The author page is not here because it is a chapter in every way
# (it is #included, and its title is its own `# Author`); it is only known by name,
# since the pages below sit in front of it.
PRAISE = SRC_DIR / "book-praise.md"
DEDICATION = SRC_DIR / "dedication.md"
RECOMMENDED_READING = SRC_DIR / "recommended-reading.md"
ACKNOWLEDGEMENTS = SRC_DIR / "acknowledgements.md"
AUTHOR_BLURB_STEM = "author-blurb"
PAGE_TITLES = {
    PRAISE: "Praise",
    DEDICATION: "Dedication",
    RECOMMENDED_READING: "Recommended Reading",
    ACKNOWLEDGEMENTS: "Acknowledgements",
}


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
BOOK_KEYS = ("title", "subtitle", "author", "version")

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


def chapter_order(master=None, src_dir=None):
    """The chapter list, in the order the master includes it.

    Taking the order from the master rather than globbing keeps every edition in
    the same sequence even when file names sort differently. Front-matter pages
    are imported by the master rather than included, so they do not appear here
    and cannot land in the middle of the book.

    Then the reverse question, which is the one that used to go unasked: is every
    chapter that exists actually in the book? A file the master never mentions is
    written and not published, and no build would have said so -- the PDF simply
    lacks it and this list simply never reaches it. So it stops the build, with
    the two ways out named.

    The EPUB and the markdown edition both read their order from here, and both
    leave a `skip: true` chapter out (the print editions get an empty stub).
    """
    master = master or MASTER
    src_dir = src_dir or SRC_DIR
    text = master.read_text("utf-8") if master.is_file() else ""
    includes = master_includes(text)
    chapters = []
    for stem in includes:
        path = src_dir / f"{stem}.md"
        if not path.is_file():
            raise BuildError(f"{show(master)} includes {stem}.typ, but {show(path)} is missing")
        meta, _ = parse_front_matter(path.read_text("utf-8"))
        if meta.get("skip") is True:
            print(f"  skipping {show(path)} -- skip: true", file=sys.stderr)
            continue
        chapters.append(path)
    if not chapters:
        raise BuildError(f"no #include lines found in {show(master)}")

    referenced = set(includes) | master_imports(text)
    unpublished = []
    for path in sorted(src_dir.rglob("*.md")):
        meta, _ = parse_front_matter(path.read_text("utf-8"))
        if meta.get("skip") is not True and chapter_stem(path, src_dir) not in referenced:
            unpublished.append(path)
    if unpublished:
        listed = ", ".join(show(path) for path in unpublished)
        raise BuildError(
            f"{show(master)} never includes or imports: {listed}\n"
            "       add the #include line that puts each one in the book, or "
            "`skip: true` in its front matter to leave it out on purpose"
        )
    return chapters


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


def chapter_body(path):
    """One chapter's markdown with its front matter removed.

    Pandoc must never see the front matter. Its markdown reader treats a leading
    `---` block as a real YAML metadata block, and in-document metadata *overrides*
    `--metadata-file` -- so a chapter with `title: Introduction` in it would
    silently retitle the whole book, and `numbered:`/`export:` would land in the
    EPUB's metadata as stray keys. The Typst path strips front matter before
    pandoc for the same reason; the EPUB and the markdown edition both use this.
    """
    return parse_front_matter(Path(path).read_text("utf-8"))[1]


# =============================================================================
#  AST helpers
# =============================================================================


def str_node(text):
    return {"t": "Str", "c": text}


def slug(text):
    """A label-safe slug: 'p_same_vs_bias' -> 'p-same-vs-bias'."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def walk(node, visit):
    """Call visit() on every dict in a pandoc AST, depth first.

    For the passes that inspect or amend a handful of node types wherever they
    occur and leave the tree's shape alone. A transform that *replaces* nodes wants
    the rebuild in md2typst.transform_ast instead, which can splice one node into
    several; this cannot.
    """
    if isinstance(node, list):
        for item in node:
            walk(item, visit)
    elif isinstance(node, dict):
        visit(node)
        if "c" in node:
            walk(node["c"], visit)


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
#   |:---------------------------------------------------|
#   | ![](images/p_same_vs_bias.svg)                    |
#   | Calling "same" is always in your favor. ...       |
#
# Left-aligned there only as a courtesy to a plain-markdown reader: `len(colspecs)`
# below is the only thing read off the column, never its alignment, so a table
# written `:---:` is still a figure and still comes out laid out the same.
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
#  Section anchors
# =============================================================================
# A cross-reference from one part of the book to another is written as an ordinary
# markdown link to the target heading's slug:
#
#   - [Huck it or work it?](#huck-or-not) -> Huck more (usually)
#
#   ### Huck or not?
#
# That form is the one both builders and the plain-markdown reading can all follow.
# GitHub slugs every heading and resolves `#huck-or-not` natively, so the source
# needs no markup a reader has to look past; pandoc slugs headings the same way,
# which is what the EPUB's links resolve against; and md2typst turns the pair into a
# Typst label and a `#link()` to it. `{#sec:foo}`-style labels stay available for
# raw-Typst `@sec:foo` references, and a target that names one is left alone here.
#
# What is shared is the detection and the one question both builders have to answer
# the same way: does this link point at anything? A dead `#target` is invisible in
# the markdown, ships as a dead href in the EPUB, and in the PDF it is a Typst
# label error a hundred lines from the prose that caused it. So it stops the build,
# here, with the near misses named -- a dead anchor is nearly always a heading that
# was reworded and left its link behind.
#
# The link may also cross a chapter. Both builders resolve that: the EPUB is one
# pandoc document, and every generated chapter is `#include`d into one master, so a
# Typst label is in scope wherever it was written. GitHub is the reading that cannot
# -- `#anchor` is page-local there -- so a crossing link is a deliberate trade rather
# than a defect, and lint reports it as a note that fails no run. What the print side
# needs in exchange is book_anchors() below: a chapter has to be told which of its own
# headings some *other* chapter points at, because md2typst drops the label of every
# heading nothing links to.


def anchor_map(blocks):
    """([anchor targets, in order], {heading identifier: level}) of one AST.

    Both halves of the convention as pandoc leaves them: what the prose links to,
    and what there is to link to. Which of those headings *count* is the caller's
    to say -- the two editions differ, see check_anchors.
    """
    targets, headings = [], {}

    def survey(node):
        kind = node.get("t")
        if kind == "Link":
            # Link = [attr, inlines, [target, title]]
            target = node["c"][2][0]
            if target.startswith("#") and len(target) > 1 and target[1:] not in targets:
                targets.append(target[1:])
        elif kind == "Header":
            level, (ident, _classes, _kvs), _inlines = node["c"]
            if ident:
                headings[ident] = level

    walk(blocks, survey)
    return targets, headings


def anchor_hint(target, available):
    """The tail of a dead-anchor message, phrased once for all three checkers.

    A dead anchor is nearly always a reworded heading or a typo, so the near misses
    are the answer and the whole list is noise -- the EPUB resolves against every
    heading in the book, and printing eighty of them buries the one that was meant.
    """
    near = difflib.get_close_matches(target, sorted(available), n=3)
    if near:
        return "did you mean " + ", ".join("#" + ident for ident in near) + "?"
    shown = sorted(available)[:8]
    listed = ", ".join("#" + ident for ident in shown) or "(none)"
    return "available: " + listed + (", ..." if len(available) > len(shown) else "")


def check_anchors(blocks, scope, min_level=1, elsewhere=()):
    """Fail the build on a section link nothing answers to; return the targets.

    `scope` and `min_level` are where the two editions differ, and they differ
    because of how each one is assembled. The EPUB is one pandoc document, so every
    heading in the book is a destination and `#anchor` reaches across chapters. A
    generated .typ is `#include`d on its own and carries only the labels md2typst
    put in it, so there the scope is the chapter -- and its own level-1 heading is
    rebuilt by hand from the front matter, so that one is not an anchor but the
    `label:` key.

    `elsewhere` is how a chapter-scoped caller widens that: the slugs md2typst has
    found in *another* chapter and will label there, which resolve in the assembled
    book even though this chapter carries nothing for them. Empty for the EPUB,
    which needs no such help.

    A target containing a colon is a deliberate `{#sec:foo}` label rather than a
    slug. Those are global, they may well point into another chapter, and Typst
    checks them itself at compile time, so they pass through unexamined.
    """
    targets, headings = anchor_map(blocks)
    available = sorted(
        ident for ident, level in headings.items() if level >= min_level and ":" not in ident
    )
    for target in targets:
        if ":" in target or target in available or target in elsewhere:
            continue
        # A heading that exists but sits above the scope: in print, the chapter's own
        # title, which is the one heading a generated .typ does not carry a slug for.
        level = headings.get(target)
        if level is not None and level < min_level:
            raise BuildError(
                f"[...](#{target}) points at the chapter's own title, which is not "
                "an anchor: the heading is rebuilt from the front matter\n"
                "       give the chapter `label: ch:name` and reference it with "
                "`@ch:name` in a raw Typst span"
            )
        raise BuildError(
            f"nothing in {scope} answers to the section link [...](#{target})\n"
            f"       {anchor_hint(target, set(available) | set(elsewhere))}"
        )
    return targets


# -- The plain-markdown reading -----------------------------------------------
# Everything above reads pandoc's AST. What follows reads the markdown text, which
# two callers need and for different reasons: lint, because GitHub's slug is the one
# reading pandoc cannot tell us about, and md2typst, because a cross-chapter anchor
# means knowing what every *other* chapter has to offer before translating this one,
# and surveying nine chapters through pandoc to translate the one that changed would
# cost more than the whole build does now.
#
# Same convention, two rules for slugging it, checked against each other rather than
# assumed equal -- that is the point of `keep a linked heading to plain words`.

FENCE = re.compile(r"^\s*(```+|~~~+)")
# The section-anchor convention: `[Huck it or work it?](#huck-or-not)` against
# `### Huck or not?`. An ATX heading, and its optional closing run of #.
ANCHOR_LINK = re.compile(r"\]\(#([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
# What a heading carries that is markup rather than words: an explicit {#sec:foo}
# label, and the emphasis and code marks a renderer removes before it slugs. `_` is
# left in place deliberately -- every one of the four readings keeps it inside a
# word, so `Blades_for` anchors as `blades_for` everywhere.
HEADING_MARKUP = re.compile(r"\{[^}]*\}|[`*]")


def prose_lines(text):
    """Yield (line number, line) for lines outside fenced code."""
    fence = None
    for number, line in enumerate(text.split("\n"), start=1):
        marker = FENCE.match(line)
        if fence is not None:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        yield number, line


def anchor_id(text):
    """A heading's anchor the way the plain-markdown reading forms it.

    GitHub's rule: lower-case, drop punctuation, spaces to hyphens. The builders
    resolve an anchor against pandoc's real identifiers (check_anchors above); this
    is the reading neither of them can see, so a heading whose two slugs part company
    fails one of the three loudly rather than linking in some editions and not others.
    """
    kept = re.sub(r"[^\w\- ]", "", HEADING_MARKUP.sub("", text).lower())
    return kept.strip().replace(" ", "-")


def markdown_anchor_map(text):
    """([(target, line)], {slug: (level, line)}, title slug) of one chapter's markdown.

    The text-level twin of anchor_map. A heading inside a fenced code block is not a
    heading, and a link inside a heading is still a link, which is why both are read
    off the same line rather than one loop each.
    """
    targets, headings, title = [], {}, None
    for number, line in prose_lines(text):
        match = HEADING.match(line)
        if match:
            ident = anchor_id(match.group(2))
            if len(match.group(1)) == 1:
                title = title or ident
            else:
                headings.setdefault(ident, (len(match.group(1)), number))
        for target in ANCHOR_LINK.findall(line):
            targets.append((target, number))
    return targets, headings, title


def book_anchors(paths):
    """Who owns each section anchor, and which chapters reach across a file to one.

    Three maps, all of them about the same edge -- a link in one chapter pointing at
    a heading in another:

        owners   {slug: [path, ...]}  every level-2+ heading in the book
        inbound  {path: {slug}}       slugs *another* chapter links to, so the labels
                                      a generated chapter has to keep even though its
                                      own prose points at none of them
        linkers  {path: {path}}       the reverse edge: who links into this file, which
                                      is what makes it stale when one of them changes

    A slug can have more than one owner -- two chapters may both have a "Catching"
    section -- and that is not an error here. It is only ambiguous for a link from
    *outside* both, and md2typst raises it there; a chapter linking to its own
    heading resolves locally and never consults this map at all.
    """
    headings, targets = {}, {}
    for path in paths:
        body = parse_front_matter(path.read_text(encoding="utf-8"))[1]
        found_targets, found_headings, _title = markdown_anchor_map(body)
        headings[path] = {
            ident for ident, (level, _line) in found_headings.items() if level >= 2
        }
        targets[path] = {ident for ident, _line in found_targets if ":" not in ident}

    owners = {}
    for path in paths:
        for ident in sorted(headings[path]):
            owners.setdefault(ident, []).append(path)

    inbound = {path: set() for path in paths}
    linkers = {path: set() for path in paths}
    for path in paths:
        for ident in sorted(targets[path]):
            if ident in headings[path]:
                continue  # chapter-local, as every anchor used to be
            for owner in owners.get(ident, ()):
                if owner != path:
                    inbound[owner].add(ident)
                    linkers[owner].add(path)
    return owners, inbound, linkers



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
#  Callout boxes
# =============================================================================
# A fenced code block naming one of these as its language is a callout, not
# code:
#
#   ```info-box
#   Prose, with *emphasis* and a footnote[^n] -- both work exactly as they do
#   anywhere else, because the builder reads this text as markdown a second
#   time rather than showing it verbatim.
#
#   [^n]: the note
#   ```
#
# Detection is this shared: which classes name a box. Construction -- Typst's
# `#info-box(..)[...]`, the EPUB's `<div class="info-box">` -- is each
# builder's own, because the two have nothing in common past "wrap this
# content and call it a box."
BOX_CLASSES = ("info-box", "tip-box", "warning-box")


def box_class(attr):
    """Which box a CodeBlock's attr names, or None if it names none of them."""
    _ident, classes, _kvs = attr
    return next((cls for cls in classes if cls in BOX_CLASSES), None)


# =============================================================================
#  Pull quotes
# =============================================================================
# A ` ```pull-quote ` fenced code block is the same fence-naming-a-language
# trick as a callout box -- CommonMark on GitHub, a real block once this
# translator reads it a second time -- but it is not a box: no icon, no color,
# no chrome, just a line or two of prose set large and in italics, so it gets
# its own class rather than joining BOX_CLASSES.
PULL_QUOTE_CLASS = "pull-quote"


def is_pull_quote(attr):
    """Whether a CodeBlock's attr names the pull-quote class."""
    _ident, classes, _kvs = attr
    return PULL_QUOTE_CLASS in classes


# =============================================================================
#  Images
# =============================================================================
# Two editions of this book are black and white -- the `bw` PDF and the `bw`
# EPUB -- and a figure is the one thing on the page the palette cannot reach. A
# matplotlib plot comes out in matplotlib's blues, and a blue line in an
# otherwise achromatic PDF puts a color plate back on the press for one figure.
#
# So the images are desaturated on the way in, by whichever route the edition
# takes: tools/grayimages.py mirrors chapters/images/ into build/images-bw/ for
# the `bw` PDF, and md2epub.py desaturates into its own media tree for the `bw`
# EPUB (its color counterpart copies the originals through untouched -- see
# `variant` in md2epub.py). Both call gray_copy below, so the two editions
# cannot disagree about what gray means.
#
# Vectors are rewritten here: an SVG is text, and relative luminance is four
# lines of arithmetic. A raster is not, so `magick -colorspace Gray` does it --
# ImageMagick is a documented dependency (README, "Installing"). When it is not
# installed the file is copied through and the build says so once, rather than a
# color photograph reaching a black-and-white book in silence.
#
# A figure can carry a raster *inside* the vector, too: matplotlib rasterizes
# some artists straight into the SVG as a base64 PNG -- a `pcolormesh` heatmap,
# say -- rather than drawing them as paths, because a few thousand tiny colored
# cells as vector paths would bloat the file for nothing a reader could see.
# grayscale_svg's regex is over `fill`/`stroke` attributes and never sees that
# color at all: it is pixels, not markup. gray_embedded_rasters below is the
# same `-colorspace Gray` gray_raster uses, piped through stdin/stdout instead
# of a temp file, so it can run once per embedded image without touching disk.

HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
RGB = re.compile(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)")
DATA_URI = re.compile(
    r'((?:xlink:href|href)=")data:image/(png|jpe?g);base64,([A-Za-z0-9+/=\s]+)(")'
)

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


def _warn_no_magick(what):
    global _warned_no_magick
    if not _warned_no_magick:
        _warned_no_magick = True
        print(
            f"  warning: magick not found, so rasters stay in color: {what}\n"
            "           install it with `brew install imagemagick`",
            file=sys.stderr,
        )


def gray_bytes(data, fmt):
    """Desaturate one in-memory raster with ImageMagick; None if it cannot be.

    `fmt:-` on both ends tells magick the format without a file extension to
    read it from, which is the point: the caller has bytes already decoded out
    of a data URI, not a path.
    """
    if shutil.which("magick") is None:
        _warn_no_magick("an embedded raster")
        return None
    proc = subprocess.run(
        ["magick", f"{fmt}:-", "-colorspace", "Gray", f"{fmt}:-"],
        input=data,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise BuildError(
            f"magick failed on an embedded {fmt} image:\n"
            f"{proc.stderr.decode(errors='replace').strip()}"
        )
    return proc.stdout


def gray_embedded_rasters(text):
    """Desaturate every base64 raster embedded in an SVG.

    Returns (text, ok): ok is False when a raster was found but ImageMagick is
    missing, matching gray_raster's contract, so the caller can report an image
    that reached the build in color rather than say so and be wrong.
    """
    ok = True

    def sub(match):
        nonlocal ok
        prefix, fmt, b64, suffix = match.groups()
        grayed = gray_bytes(base64.b64decode(b64), fmt)
        if grayed is None:
            ok = False
            return match.group(0)
        encoded = base64.b64encode(grayed).decode("ascii")
        return f"{prefix}data:image/{fmt};base64,{encoded}{suffix}"

    return DATA_URI.sub(sub, text), ok


def gray_raster(src, dest):
    """Desaturate a raster with ImageMagick. False if it is not installed.

    `-colorspace Gray` converts the pixels rather than tagging a profile, so the
    result is gray to anything that reads it -- Typst embedding the JPEG, or an
    EPUB reader on a screen that has never heard of a color plate.
    """
    if shutil.which("magick") is None:
        _warn_no_magick(show(src))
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
        text, ok = gray_embedded_rasters(grayscale_svg(src.read_text(encoding="utf-8")))
        dest.write_text(text, encoding="utf-8")
        return ok
    if gray_raster(src, dest):
        return True
    shutil.copy2(src, dest)
    return False
