#!/usr/bin/env python3
"""Build the EPUB edition: markdown -> pandoc AST -> epub.

The print editions go through Typst; this one does not. Pandoc reads the same
chapters and writes EPUB directly, with these things fixed up in between:

  figures   The one-column image table convention (see md2typst.py) has to come
            out as a real <figure>/<figcaption>, not an HTML table.
  quotes    An attributed blockquote's source line (again see md2typst.py) has no
            slot in HTML any more than it has one in markdown, so it becomes a
            div the stylesheet can set apart.
  color     The EPUB is black and white, so images are desaturated on the way in
            -- SVGs by luminance, rasters with ImageMagick, both in common.py so
            the `bw` PDF gets the same answer -- and the stylesheet is grays only.
            Styling lives in tools/epub.css, which is appended to pandoc's
            default sheet rather than replacing it.
  metadata  Title, author, dedication and version are read from the book's TOML,
            the same file the Typst side reads (helpers.typ), so the two editions
            cannot drift apart. The identifier is derived from two of them rather
            than left to pandoc, which would invent a new one per build -- see
            book_id.
  cover     A reflowable book has no title page and a reader shows a cover image
            on the shelf, so build.sh renders the print cover and passes it in.

The front matter the master arranges rather than includes is built here to match:
the advance-praise page from chapters/book-praise.md, the dedication from the same
TOML the Typst side reads it from.

Unlike the Typst path, typography is left to pandoc's `smart` extension: there
is no Typst to curl quotes and fold dashes at render time, so the reader has to
do it. That is the one deliberate difference between the two pipelines.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

# The conventions and the metadata are shared with the Typst path rather than
# restated: the two editions must not disagree about what a figure is, what a
# quotation's source is, or what the book is called. common.py says so at length.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    EPUB_OUT,
    MASTER,
    ROOT,
    BuildError,
    book_meta,
    cell_inlines,
    chapter_stem,
    check_anchors,
    figure_parts,
    gray_copy,
    master_imports,
    master_includes,
    pandoc,
    parse_front_matter,
    show,
    slug,
    split_attribution,
    str_node,
)

SRC_DIR = ROOT / "chapters"
PRAISE = SRC_DIR / "book-praise.md"
BUILD_DIR = ROOT / "build" / "epub"
# Named from common.SLUG, like the master and the PDFs, so the book's name is
# written in one place. build.sh passes --output anyway; this is the default for a
# bare `tools/md2epub.py`.
OUT = EPUB_OUT

# `smart` is ON here, the opposite of the Typst reader. Typst does its own
# typography at render time; an EPUB has no such stage, so pandoc has to emit the
# real quotes, dashes and ellipses itself.
READER_FORMAT = "markdown+tex_math_dollars+tex_math_single_backslash"

# The same list helpers.typ tabulates, and for the same reason: neither Typst nor a
# bare strftime gives a locale-independent month name, and the two editions have to
# print the build date identically -- "August 9, 2026".
MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

# Grays only -- this edition is black and white by definition. Additive to
# pandoc's default epub.css; the file says so at the top and explains why.
STYLESHEET = Path(__file__).resolve().parent / "epub.css"

# Raw Typst is meaningless to the EPUB writer, which drops it without a word --
# so a `{=typst}` escape hatch in the markdown costs this edition whatever it
# held. Snippets whose whole purpose is to render text get a plain-text stand-in
# here; anything else stops the build, because a warning in a four-target build
# scrolls past and the content is gone. The keys are matched against the stripped
# snippet, so they stay in step with helpers.typ.
TYPST_TEXT = {
    "#latex": "LaTeX",
}

# The way to say "this snippet is print-only, drop it": a marker anywhere in the
# raw block, which Typst reads as an ordinary comment.
#
#     ```{=typst}
#     // epub-drop-ok -- a page break has no meaning in a reflowable book
#     #pagebreak()
#     ```
DROP_OK = "epub-drop-ok"

# Every destination this build has claimed, so a second image cannot quietly take
# a file that already belongs to another (see prepare_image).
PREPARED = {}


# =============================================================================
#  Book identity
# =============================================================================
# Title, subtitle, author, dedication and version come from the book's TOML via
# book_meta(), which the Typst side reads too (helpers.typ). Only the chapter
# *order* still comes out of the master, deliberately: those `#include` lines are
# the book's table of contents, and Typst cannot loop an include, so the alternative
# would be a second list to keep in step with them.


def chapter_order():
    """The chapter list, in the order the master includes it.

    Taking the order from the master rather than globbing keeps the EPUB and the
    PDF in the same sequence even when file names sort differently. Front-matter
    pages are imported by the master rather than included, so they do not appear
    here and cannot land in the middle of the book.

    Then the reverse question, which is the one that used to go unasked: is every
    chapter that exists actually in the book? A file the master never mentions is
    written and not published, and neither build would have said so -- the PDF
    simply lacks it and this list simply never reaches it. So it stops the build,
    with the two ways out named.
    """
    text = MASTER.read_text("utf-8")
    includes = master_includes(text)
    chapters = []
    for stem in includes:
        path = SRC_DIR / f"{stem}.md"
        if not path.is_file():
            raise BuildError(f"{show(MASTER)} includes {stem}.typ, but {show(path)} is missing")
        # `skip: true` has to be honored here too. The print editions get an empty
        # stub in place of a skipped chapter; this edition simply leaves it out,
        # and saying so is better than a chapter quietly missing from one format.
        meta, _ = parse_front_matter(path.read_text("utf-8"))
        if meta.get("skip") is True:
            print(f"  skipping {show(path)} -- skip: true", file=sys.stderr)
            continue
        chapters.append(path)
    if not chapters:
        raise BuildError(f"no #include lines found in {show(MASTER)}")

    referenced = set(includes) | master_imports(text)
    unpublished = []
    for path in sorted(SRC_DIR.rglob("*.md")):
        meta, _ = parse_front_matter(path.read_text("utf-8"))
        if meta.get("skip") is not True and chapter_stem(path, SRC_DIR) not in referenced:
            unpublished.append(path)
    if unpublished:
        listed = ", ".join(show(path) for path in unpublished)
        raise BuildError(
            f"{show(MASTER)} never includes or imports: {listed}\n"
            "       add the #include line that puts each one in the book, or "
            "`skip: true` in its front matter to leave it out on purpose"
        )
    return chapters


def chapter_body(path):
    """One chapter's markdown with its front matter removed.

    Pandoc must never see the front matter. Its markdown reader treats a leading
    `---` block as a real YAML metadata block, and in-document metadata *overrides*
    `--metadata-file` -- so a chapter with `title: Introduction` in it would
    silently retitle the whole book, and `numbered:`/`export:` would land in the
    EPUB's metadata as stray keys. The Typst path strips front matter before
    pandoc for the same reason; this keeps the two paths honest about it.
    """
    return parse_front_matter(path.read_text("utf-8"))[1]


# =============================================================================
#  Images
# =============================================================================
# Desaturation itself is common.py's -- the `bw` PDF needs exactly the same
# answer, and two implementations of "gray" would eventually disagree.


def prepare_image(src, media_dir):
    """Copy an image into the build tree, desaturating it.

    The destination mirrors the source's path under chapters/ rather than using
    its bare file name: two images called x.svg in different folders would
    otherwise land on the same file, and the second would silently replace the
    first. Anything from outside chapters/ keeps its name, and a genuine
    collision is reported rather than resolved.
    """
    source = (SRC_DIR / src).resolve() if not Path(src).is_absolute() else Path(src)
    if not source.is_file():
        raise BuildError(f"image not found: {show(source)}")

    try:
        relative = source.relative_to(SRC_DIR)
    except ValueError:
        relative = Path(source.name)
    dest = media_dir / relative

    claimed = PREPARED.get(dest)
    if claimed is not None and claimed != source:
        raise BuildError(
            f"two images want {show(dest)}: {show(claimed)} and {show(source)}"
        )
    PREPARED[dest] = source

    # gray_copy warns for itself when a raster cannot be converted, so there is
    # nothing to add here: this edition is black and white either way, and the
    # one file that stays in color has already said so.
    gray_copy(source, dest)
    return dest


# =============================================================================
#  AST transform
# =============================================================================


def inline_div(cls, inlines):
    """A one-paragraph Div, since a pandoc Para cannot carry a class of its own."""
    return {"t": "Div", "c": [["", [cls], []], [{"t": "Para", "c": inlines}]]}


def figure_from_table(table, media_dir):
    """Rewrite a one-column image table as a pandoc Figure; None if it is not one.

    common.figure_parts decides whether this is a figure at all, so the two
    editions cannot disagree; the rest is the EPUB construction. The short caption
    goes in the Figure's own short-caption slot, where an EPUB simply ignores it.
    """
    parts = figure_parts(table)
    if parts is None:
        return None
    image, short_blocks, long_blocks = parts

    attr, alt, (src, title) = image["c"]
    ident, classes, kvs = attr
    dest = prepare_image(src, media_dir)

    long_run = transform(cell_inlines(long_blocks), media_dir)
    short_run = transform(cell_inlines(short_blocks), media_dir)

    # Alt text matters here in a way it does not in print: it is what a screen
    # reader announces. The long caption is the best description we have.
    figure_image = {
        "t": "Image",
        "c": [["", classes, kvs], long_run or alt, [str(dest), title]],
    }
    caption_blocks = [{"t": "Plain", "c": long_run}] if long_run else []
    return {
        "t": "Figure",
        "c": [
            [ident, [], []],
            [short_run or None, caption_blocks],
            [{"t": "Plain", "c": [figure_image]}],
        ],
    }


def transform(node, media_dir):
    """Rewrite figure tables and repoint every image at the build tree."""
    if isinstance(node, list):
        return [transform(item, media_dir) for item in node]
    if not isinstance(node, dict):
        return node

    kind = node.get("t")

    if kind == "Table":
        figure = figure_from_table(node["c"], media_dir)
        if figure is not None:
            return figure

    if kind == "BlockQuote":
        split = split_attribution(node["c"])
        if split is not None:
            quoted, source = split
            # HTML has no attribution slot either, so the source becomes a div the
            # stylesheet can set flush right -- this edition's answer to the
            # `attribution:` the Typst path hands to `quote`. It stays inside the
            # <blockquote>, where it belongs semantically.
            return {
                "t": "BlockQuote",
                "c": transform(quoted, media_dir)
                + [
                    inline_div(
                        "quote-source",
                        [str_node("— "), *transform(source, media_dir)],
                    )
                ],
            }

    if kind in ("RawInline", "RawBlock"):
        fmt, text = node["c"]
        if fmt == "typst":
            plain = TYPST_TEXT.get(text.strip())
            if plain is not None and kind == "RawInline":
                return {"t": "Str", "c": plain}
            snippet = " ".join(text.split())[:60]
            if DROP_OK in text:
                print(f"  print-only, dropped: {snippet}", file=sys.stderr)
                return node
            raise BuildError(
                f"raw Typst has no EPUB equivalent and would be dropped: {snippet}\n"
                f"       either add a plain-text stand-in to TYPST_TEXT in "
                f"{show(Path(__file__))}, or mark the snippet print-only with a "
                f"`// {DROP_OK}` comment inside it"
            )
        return node

    if kind == "Image":
        attr, alt, (src, title) = node["c"]
        if not re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", src):
            src = str(prepare_image(src, media_dir))
        return {"t": "Image", "c": [attr, transform(alt, media_dir), [src, title]]}

    if "c" in node:
        return {**node, "c": transform(node["c"], media_dir)}
    return node


# =============================================================================
#  Build
# =============================================================================


def praise_blocks(book):
    """The advance-praise page, as its own section so it lands on its own file.

    The blurbs come from chapters/book-praise.md -- the same file the print
    editions set this page from -- one attributed blockquote each. The em dash in
    front of a source is added here, because the markdown writes it as `---` and
    that is a marker rather than punctuation. The blurb's *quotation marks* are not
    added: they are in the markdown, the way every quotation in this book is
    written, and a page that supplied its own would print two pairs.

    Same arrangement as the dedication below, with one difference: this page's
    level-1 header carries real text ("Praise for <title>"), so the stylesheet
    styles it rather than hiding it. A file with no blurbs in it yields no blocks
    at all, and the EPUB simply opens on the dedication.
    """
    if not PRAISE.is_file():
        return []
    # Same as the chapters: the front matter is stripped before pandoc sees it, or
    # this file's `export:` key would land in the EPUB's metadata.
    doc = json.loads(
        pandoc([f"--from={READER_FORMAT}", "--to=json"], chapter_body(PRAISE))
    )

    body = []
    for block in doc["blocks"]:
        if block.get("t") != "BlockQuote":
            continue
        split = split_attribution(block["c"])
        blurb, source = split if split is not None else (block["c"], None)
        body.append(inline_div("praise-blurb", cell_inlines(blurb)))
        if source is not None:
            body.append(inline_div("praise-source", [str_node("— "), *source]))
    if not body:
        return []

    return [
        {
            "t": "Header",
            "c": [
                1,
                ["praise", ["unnumbered", "unlisted"], []],
                [{"t": "Str", "c": f"Praise for {book['title']}"}],
            ],
        },
        {"t": "Div", "c": [["", ["praise"], []], body]},
    ]


def dedication_blocks(book):
    """The dedication, as its own section so it lands on its own EPUB page.

    Read from the book's TOML rather than restated here, for the same
    reason the chapter order comes from the master: one edit, both editions.

    The empty level-1 header is what earns the dedication its own file, since
    --split-level=1 splits on those. Without it pandoc invents a section named
    after the book and puts that in the table of contents. `unlisted` keeps the
    header out of the nav, `unnumbered` out of the numbering, and the stylesheet
    hides the empty <h1> itself.
    """
    text = book["dedication"]
    if not text:
        return []
    return [
        {"t": "Header", "c": [1, ["dedication", ["unnumbered", "unlisted"], []], []]},
        {
            "t": "Div",
            "c": [
                ["", ["dedication"], [["epub:type", "dedication"]]],
                [{"t": "Para", "c": [{"t": "Str", "c": text}]}],
            ],
        },
    ]


# A nickname in quotes is part of how the author is credited on the cover but has
# no business in an identifier, so `Justin "Juice" Shacklette` identifies as
# justin-shacklette. Both curly and straight double quotes, since the TOML writes
# the real glyphs.
NICKNAME = re.compile(r'["“][^"”]*["”]')


def book_id(book):
    """The EPUB's stable identity: kebab-case title and author, no version.

    Pandoc invents a fresh `urn:uuid` for every build when nothing is supplied,
    which makes each rebuild a *different book* to anything that reads
    <dc:identifier>: a reader will not replace v0.1 with v0.2, and a library will
    shelve both. Deriving it from the title and the author instead means a new
    version arrives as an update to the same book, which is what a version is.
    The version deliberately stays out of it, and so does the date.
    """
    return slug(f"{book['title']} {NICKNAME.sub(' ', book['author'])}")


def metadata_yaml(book, iso_date):
    title = book["title"]
    subtitle = book["subtitle"]
    author = book["author"]
    version = book["version"]
    # build.sh passes one date for every edition in the run; falling back to the
    # clock keeps a bare `tools/md2epub.py` working. Formatted from the table
    # above rather than with strftime, so the month name cannot follow a locale.
    today = datetime.date.fromisoformat(iso_date) if iso_date else datetime.date.today()
    date = f"{MONTH_NAMES[today.month - 1]} {today.day}, {today.year}"
    # Quoting everything keeps a colon in a subtitle from breaking the YAML.
    return "\n".join(
        [
            "---",
            f'identifier: "{book_id(book)}"',
            "title:",
            "- type: main",
            f'  text: "{title}"',
            "- type: subtitle",
            f'  text: "{subtitle}"',
            f'author: "{author}"',
            'lang: "en"',
            # Pandoc prints this verbatim on the title page but normalizes
            # <dc:date> to ISO 8601, which is what the spec wants, so the long
            # form here costs nothing.
            f'date: "{date}"',
            f'rights: "© {today.year} {author}. v{version}."',
            f'version: "{version}"',
            "---",
            "",
        ]
    )


def build(out_path, iso_date="", cover=None):
    book = book_meta()
    chapters = chapter_order()

    media_dir = BUILD_DIR / "media"
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)

    doc = json.loads(
        # The chapters go in as text with their front matter stripped, not as file
        # paths -- see chapter_body. Joined with a blank line, which is what pandoc
        # does between multiple input files anyway.
        pandoc(
            [f"--from={READER_FORMAT}", "--to=json"],
            "\n\n".join(chapter_body(chapter) for chapter in chapters),
        )
    )
    # Section links (`[Huck it or work it?](#huck-or-not)` -- see common.py) need no
    # rewriting for this edition: every chapter is in one pandoc document, so the
    # writer resolves an internal link to the right split file and anchor by itself,
    # which is also why the scope here is the book rather than the chapter. What it
    # will not do is complain about a target nothing answers to -- that ships as a
    # dead href, and a tap on a dead link in a reader does nothing at all.
    check_anchors(doc["blocks"], "the book")
    # Front matter first, in the order the print editions set it: praise, then
    # dedication, then the chapters.
    doc["blocks"] = (
        praise_blocks(book) + dedication_blocks(book) + transform(doc["blocks"], media_dir)
    )

    # `--css` REPLACES pandoc's default epub.css rather than adding to it, which
    # would drop the baseline typography for lists, code, tables and headings.
    # Concatenating the default first keeps it and lets tools/epub.css override.
    if not STYLESHEET.is_file():
        raise BuildError(f"stylesheet not found: {show(STYLESHEET)}")
    css = BUILD_DIR / "epub.css"
    css.write_text(
        pandoc(["--print-default-data-file=epub.css"])
        + "\n"
        + STYLESHEET.read_text("utf-8"),
        "utf-8",
    )
    meta = BUILD_DIR / "metadata.yaml"
    meta.write_text(metadata_yaml(book, iso_date), "utf-8")

    # A reflowable book has no title page of its own the way the PDF does, and a
    # reader shows the cover image on the shelf, so it gets the print cover:
    # build.sh renders page 1 of the color edition to PNG and passes it in. Should
    # the book ever get a cover drawn for it rather than typeset -- an SVG, most
    # likely -- point --cover at that file instead and the render step goes away.
    #
    # A path that was given and is not there is an error: a coverless EPUB is a
    # blank tile in a library, which is precisely the thing nobody notices.
    cover_args = []
    if cover is not None:
        if not Path(cover).is_file():
            raise BuildError(f"cover image not found: {show(cover)}")
        cover_args = [f"--epub-cover-image={cover}"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pandoc(
        [
            "--from=json",
            "--to=epub3",
            f"--metadata-file={meta}",
            f"--css={css}",
            *cover_args,
            # MathML is the EPUB3 standard for math and needs no JavaScript.
            "--mathml",
            "--toc",
            "--toc-depth=3",
            # One EPUB chapter per `# Heading`, matching the book's structure.
            "--split-level=1",
            f"--output={out_path}",
        ],
        json.dumps(doc),
    )
    return out_path, len(chapters)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--output", type=Path, default=OUT, help=f"default: {show(OUT)}")
    ap.add_argument(
        "--date",
        default="",
        metavar="YYYY-MM-DD",
        help="the build date to print; defaults to today. build.sh passes one "
        "value for every edition in the run so they cannot disagree.",
    )
    ap.add_argument(
        "--cover",
        type=Path,
        default=None,
        metavar="IMAGE",
        help="cover image; build.sh renders the print cover and passes it here. "
        "Without it the EPUB has no cover at all.",
    )
    args = ap.parse_args()

    if shutil.which("pandoc") is None:
        sys.exit("pandoc not found on PATH -- install it with `brew install pandoc`")

    try:
        out_path, count = build(args.output, args.date, args.cover)
    except BuildError as exc:
        sys.exit(f"FAIL {exc}")
    print(f"  ok {count} chapters -> {show(out_path)}")


if __name__ == "__main__":
    main()
