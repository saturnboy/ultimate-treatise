#!/usr/bin/env python3
"""Check the book's markdown for mistakes that do not show up in the source.

Every check here exists because the defect it catches is *invisible* while you
write: the markdown looks right, the build succeeds, and the damage only shows up
in the PDF -- or does not show up at all, which is worse. A missing blank line
turns a nested list into one flat paragraph of escaped bullets. A pasted smart
quote reads exactly like a straight one. A stray `"` in front of a blockquote
marker quietly demotes an epigraph to body text. All three shipped in this book
before this file existed.

Checks that fail the run (exit 1):

    flat-list      a list that starts on the line after a paragraph, which
                   markdown reads as lazy continuation, not a list
    smart-quotes   curly quotes, `...` or `->` in prose (tools/fixquotes.py fixes them)
    odd-quotes     a paragraph with an odd number of `"`, so Typst's smartquote
                   pairing will open a quotation it never closes
    empty-item     a list marker with nothing after it
    front-matter   a malformed line, or a key the translator does not know --
                   an unknown key is silently ignored, so `numbred: false`
                   quietly builds a numbered chapter
    missing-image  an image the markdown points at that is not on disk
    bad-anchor     a `[text](#anchor)` section link no heading in the book
                   answers to, so every reading of it links nowhere

Checks that only report (exit 0, or 1 under --strict):

    odd-emphasis   a paragraph with an odd number of `_`, usually a broken
                   emphasis span
    dup-label      two figures that would land on the same Typst label, which
                   makes any @fig: reference to it ambiguous
    fixme          a FIXME marker (TODO is not one): expected in a draft, not at release
    orphan         a chapter the master neither includes nor imports, so it is
                   written but not in the book

Reported, and outside the exit status even under --strict:

    cross-chapter  a section link into another chapter: the PDF and the EPUB
                   resolve it, GitHub's page-local #anchor cannot

    tools/lint.py                     # every chapters/**/*.md
    tools/lint.py --strict            # warnings fail too, for a release check
    tools/lint.py chapters/3-offense.md

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# The front-matter parser, the slug rule, the quote table and the master's chapter
# list all belong to the build, not to the linter. Importing them is the point: a
# check that restated any of them would drift from the thing it is meant to be
# checking.
from common import (  # noqa: E402
    MASTER,
    ROOT,
    SRC_DIR,
    BuildError,
    anchor_hint,
    chapter_stem,
    master_imports,
    master_includes,
    parse_front_matter,
    show,
    slug,
)
# The section-anchor convention, read the plain-markdown way. Shared with md2typst,
# which needs the same reading to resolve a cross-chapter link, so the two cannot
# drift: common.py owns the regexes, GitHub's slug rule, and the book-wide survey.
from common import (  # noqa: E402,F401
    ANCHOR_LINK,
    HEADING,
    HEADING_MARKUP,
    anchor_id,
    book_anchors,
    markdown_anchor_map,
    prose_lines,
)
from fixquotes import fold  # noqa: E402

# Keys md2typst.py acts on. Anything else in front matter is ignored by the
# build, which is exactly why a typo in one needs to be an error here.
KNOWN_KEYS = {"title", "numbered", "minitoc", "label", "skip", "export"}

LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])(\s+|$)")
EMPTY_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s*$")
# A line that cannot be the start of a paragraph, so a list under it is fine.
NOT_PARAGRAPH = re.compile(r"^\s*(#|>|\||:|$)")
CODE_SPAN = re.compile(r"`+[^`]*`+")
MATH = re.compile(r"\$\$.*?\$\$|\$[^$\n]*\$", re.S)
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
# The figure convention: an image alone in a row of a one-column table. Matched
# textually, because the alternative is running the whole pandoc pass on every
# build just to learn what a figure's label would be.
FIGURE_ROW = re.compile(r"^\s*\|[^|]*!\[[^\]]*\]\(([^)\s]+)\)\s*(\{[^}]*\})?[^|]*\|")
EXPLICIT_LABEL = re.compile(r"#(fig:[A-Za-z0-9:_-]+)")
LINK_DEST = re.compile(r"\]\([^)]*\)|<[^>\s]+>")
# A URL written bare, as in a footnote. Pandoc leaves its underscores and quotes as
# text, so they are not emphasis or quotation to count.
BARE_URL = re.compile(r"\bhttps?://\S+")
FIXME = re.compile(r"\b(FIXME|fixme)\b")

ERRORS = {
    "flat-list",
    "smart-quotes",
    "odd-quotes",
    "empty-item",
    "front-matter",
    "missing-image",
    "bad-anchor",
}

# Reported, and deliberately outside the exit status altogether -- not even
# `--strict` turns one into a failure. A note is for something the book does on
# purpose and pays a known price for, where a warning would either nag on every
# build or fail every release for as long as the prose is written that way.
NOTES = {"cross-chapter"}


class Problem:
    def __init__(self, path, line, code, message):
        self.path, self.line, self.code, self.message = path, line, code, message

    @property
    def fatal(self):
        return self.code in ERRORS

    @property
    def note(self):
        return self.code in NOTES

    def __str__(self):
        mark = "error" if self.fatal else ("note" if self.note else " warn")
        return f"{mark} {show(self.path)}:{self.line}: [{self.code}] {self.message}"


def print_blocks(problems, header_word):
    """Print one `-- {header_word}: {code} --` block per code, in the order each
    code first turned up, so a run of fixme markers or cross-chapter links reads
    together instead of interleaved with every other check across the book."""
    order, grouped = [], {}
    for problem in problems:
        if problem.code not in grouped:
            grouped[problem.code] = []
            order.append(problem.code)
        grouped[problem.code].append(problem)
    for code in order:
        print(f"-- {header_word}: {code} --")
        for problem in sorted(grouped[code], key=lambda p: (show(p.path), p.line)):
            print(f"{show(problem.path)}:{problem.line}: {problem.message}")
        print()


def paragraphs(text):
    """Yield (line number of the first line, block text) for blank-line-separated
    blocks outside fenced code."""
    start, buffer = None, []
    for number, line in prose_lines(text):
        if line.strip():
            start = start or number
            buffer.append(line)
        elif buffer:
            yield start, "\n".join(buffer)
            start, buffer = None, []
    if buffer:
        yield start, "\n".join(buffer)


def bare(text):
    """Prose with code spans, math, link destinations and bare URLs blanked out.

    Those carry characters that would otherwise read as unbalanced punctuation:
    `20"` in a code span, `P_{HH}` in math, `p_same_vs_bias.svg` in an image path,
    `v=1_V42CTgCJs` in a YouTube URL.
    """
    text = MATH.sub(" ", text)
    text = CODE_SPAN.sub(" ", text)
    text = LINK_DEST.sub(" ", text)
    return BARE_URL.sub(" ", text)


def check_lists(path, text):
    previous = ("", 0)
    for number, line in prose_lines(text):
        prior, prior_number = previous
        previous = (line, number)
        if EMPTY_ITEM.match(line):
            yield Problem(path, number, "empty-item", "list item with no content")
            continue
        if not LIST_ITEM.match(line) or not prior.strip():
            continue
        if LIST_ITEM.match(prior) or NOT_PARAGRAPH.match(prior):
            continue
        yield Problem(
            path,
            number,
            "flat-list",
            "list starts right after a paragraph line, so markdown folds it into "
            f"that paragraph -- add a blank line after line {prior_number}",
        )


def check_quotes(path, text):
    for number, count in fold(text)[1]:
        yield Problem(
            path, number, "smart-quotes",
            f"{count} curly quote(s), ASCII ellipsis or arrow(s); run tools/fixquotes.py",
        )
    for number, block in paragraphs(text):
        stripped = bare(block)
        # A `"` right after a digit is an inch mark, which Typst sets as a prime
        # and which never takes part in quote pairing.
        quotes = [m for m in re.finditer(r'"', stripped) if not (m.start() and stripped[m.start() - 1].isdigit())]
        if len(quotes) % 2:
            yield Problem(
                path, number, "odd-quotes", f"{len(quotes)} double quotes in this paragraph"
            )
        if stripped.count("_") % 2:
            yield Problem(
                path, number, "odd-emphasis", f"{stripped.count('_')} underscores in this paragraph"
            )


def check_front_matter(path, text):
    try:
        meta, _ = parse_front_matter(text)
    except BuildError as exc:
        yield Problem(path, 2, "front-matter", str(exc))
        return
    for key in meta:
        if key not in KNOWN_KEYS:
            known = ", ".join(sorted(KNOWN_KEYS))
            yield Problem(
                path, 2, "front-matter", f"unknown key {key!r}; the build knows only: {known}"
            )


def check_images(path, text):
    for number, line in prose_lines(text):
        for src in IMAGE.findall(line):
            if re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", src) or src.startswith("//"):
                continue
            target = (ROOT / src.lstrip("/")) if src.startswith("/") else (path.parent / src)
            if not target.is_file():
                yield Problem(path, number, "missing-image", f"no such file: {show(target)}")


def anchor_id(text):
    """The anchor a heading answers to in the plain-markdown reading.

    GitHub's rule, and the reason this is not common.py's slug(): fold to lower
    case, drop everything that is not a letter, digit, hyphen or underscore, and
    turn each space into a hyphen. Runs are not collapsed, because GitHub does not
    collapse them.

    Pandoc computes its own slug for the PDF and the EPUB, and agrees with this one
    for ordinary heading text; they part company over a `--`, a period or a leading
    digit. Each side is checked by whoever can be exact about it -- the builders
    against pandoc's real identifiers (common.check_anchors), the plain reading
    here -- so a heading in that divergent class fails one of the three loudly
    rather than quietly linking in some editions and not others.
    """
    kept = re.sub(r"[^\w\- ]", "", HEADING_MARKUP.sub("", text).lower())
    return kept.strip().replace(" ", "-")


def check_anchors(path, text, owners=None):
    """A section link the plain-markdown reading cannot resolve.

    The same defect as a missing image, in the one medium nothing else can check.
    Both builders fail on a dead `#target` already, but neither of them can see what
    GitHub makes of the heading, and a dead anchor there is a link that quietly does
    nothing when a reader clicks it.

    `owners` is the book's heading index (common.book_anchors), and it splits the
    dead anchors from the deliberate ones. A target no heading *anywhere* answers to
    is an error as it always was. A target owned by another chapter is a cross-chapter
    reference: both PDF and EPUB resolve it, GitHub cannot -- `#anchor` links are
    page-local there, whatever the build does -- so it is reported as a note and
    fails nothing. That is the trade the form is chosen for, not a defect to fix.
    """
    _targets, found, title = markdown_anchor_map(text)
    headings = {ident: line for ident, (_level, line) in found.items()}
    owners = owners or {}

    for number, line in prose_lines(text):
        for target in ANCHOR_LINK.findall(line):
            # A colon means a deliberate {#sec:foo} label rather than a slug, which
            # is Typst's to resolve and no anchor at all in the plain reading.
            if ":" in target or target in headings:
                continue
            if target == title:
                yield Problem(
                    path,
                    number,
                    "bad-anchor",
                    f"#{target} is the chapter's own title, which the build does not "
                    "make an anchor -- use the front matter's `label:` key",
                )
                continue
            across = [owner for owner in owners.get(target, ()) if owner != path]
            if across:
                where = ", ".join(show(owner) for owner in across)
                yield Problem(
                    path,
                    number,
                    "cross-chapter",
                    f"links to #{target} in {where}",
                )
                continue
            yield Problem(
                path,
                number,
                "bad-anchor",
                f"no heading in the book answers to #{target} -- "
                f"{anchor_hint(target, set(headings) | set(owners))}",
            )


def check_fixme(path, text):
    """One problem per file rather than per marker.

    A draft is *supposed* to be full of these, and fifteen of them printed on
    every build is how a linter teaches you to stop reading its output.
    """
    lines = [number for number, line in prose_lines(text) if FIXME.search(line)]
    if lines:
        where = ", ".join(str(number) for number in lines)
        yield Problem(
            path,
            lines[0],
            "fixme",
            f"{len(lines)} fixme{'' if len(lines) == 1 else 's'} at line{'' if len(lines) == 1 else 's'} {where}",
        )


def master_references():
    """Every chapters/*.md the master pulls in, by either include or import."""
    return set(master_includes()) | master_imports()


def check_orphan(path, text, referenced):
    meta, _ = parse_front_matter(text)
    if meta.get("skip") is True:
        return
    try:
        stem = chapter_stem(path)
    except ValueError:
        return
    if stem not in referenced:
        yield Problem(
            path, 1, "orphan", f"{show(MASTER)} never includes or imports build/chapters/{stem}.typ"
        )


def figure_labels(path, text):
    """Yield (label, line number) for every figure in one file.

    Mirrors md2typst.figure_from_table: a deliberate {#fig:name} wins, otherwise
    the label is `fig:` plus the image's file stem -- which is why two figures
    built from one image file collide.
    """
    for number, line in prose_lines(text):
        match = FIGURE_ROW.match(line)
        if not match:
            continue
        src, attrs = match.group(1), match.group(2) or ""
        explicit = EXPLICIT_LABEL.search(attrs)
        label = explicit.group(1) if explicit else "fig:" + slug(Path(src).stem)
        yield label, number


def check_labels(sources):
    """Figures across the whole book that would share a Typst label."""
    seen = {}
    for path in sources:
        for label, number in figure_labels(path, path.read_text(encoding="utf-8")):
            if label in seen:
                first_path, first_line = seen[label]
                yield Problem(
                    path,
                    number,
                    "dup-label",
                    f"<{label}> is already used by {show(first_path)}:{first_line}; "
                    "any @" + label + " reference would be ambiguous -- "
                    "give one figure an explicit {#fig:name}",
                )
            else:
                seen[label] = (path, number)


def lint(path, referenced, owners=None):
    text = path.read_text(encoding="utf-8")
    problems = []
    problems += check_front_matter(path, text)
    problems += check_lists(path, text)
    problems += check_quotes(path, text)
    problems += check_images(path, text)
    problems += check_anchors(path, text, owners)
    problems += check_fixme(path, text)
    problems += check_orphan(path, text, referenced)
    return sorted(problems, key=lambda p: (p.line, p.code))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sources", nargs="*", type=Path, help="specific .md files")
    ap.add_argument("--strict", action="store_true", help="warnings fail the run too")
    args = ap.parse_args()

    sources = [p.resolve() for p in args.sources] or sorted(SRC_DIR.rglob("*.md"))
    if not sources:
        sys.exit(f"no markdown found under {show(SRC_DIR)}")

    referenced = master_references()
    # Anchors resolve against the whole book, so the index is built from every
    # chapter even when one file was named: a cross-chapter link is only readable as
    # one if the chapter it points into is in view.
    owners = book_anchors(sorted(SRC_DIR.rglob("*.md")))[0]
    problems = []
    for src in sources:
        if not src.is_file():
            sys.exit(f"no such file: {show(src)}")
        problems += lint(src, referenced, owners)
    # Duplicate labels are the one check that needs the whole book at once: the
    # two figures that collide are usually in different chapters.
    problems += check_labels(sources)

    errors = [p for p in problems if p.fatal]
    others = [p for p in problems if not p.fatal]
    warnings = sum(1 for p in others if not p.note)
    notes = sum(1 for p in others if p.note)

    print_blocks(errors, "ERROR")
    print_blocks(others, "warning")

    tally = f"{len(errors)} error(s), {warnings} warning(s) in {len(sources)} file(s)"
    if notes:
        tally += f", {notes} note(s)"
    if errors or (warnings and args.strict):
        sys.exit(tally)
    print(f"  ok {tally}")


if __name__ == "__main__":
    main()
