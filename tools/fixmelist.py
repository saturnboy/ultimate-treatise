#!/usr/bin/env python3
"""Collect every fixme in the book's markdown into a single fixme.md.

A draft is full of `fixme` markers, and lint folds them into one line per chapter
because fifteen warnings a build is how a linter teaches you to stop reading. This is
the other half: the list itself, to work through. One section per marker, headed by
where it sits -- the chapter, then each heading above it down to the one it is under:

    # Fixme

    ## 3 Offense - Throwing - Forehands

    fixme

The chapter is its file's number and its `# Title`; a chapter without a number in
its file name (`author-blurb.md`) is headed by its title alone. Chapters come in the
order the master includes them, then the front-matter pages. The marker is whatever
lint calls one (FIXME, either case; TODO is not one), found outside fenced code. The text under
a heading is the source line it was on, and for a definition (`: fixme`) the term
above it comes along, since the marker alone says nothing.

    tools/fixmelist.py              # write fixme.md at the repo root
    tools/fixmelist.py -o notes.md  # or somewhere else
    tools/fixmelist.py --stdout     # print it, write nothing

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    HEADING,
    HEADING_MARKUP,
    ROOT,
    SRC_DIR,
    chapter_stem,
    master_imports,
    master_includes,
    prose_lines,
)
from lint import FIXME  # noqa: E402

NUMBERED = re.compile(r"^(\d+)-")
EMPHASIS_UNDERSCORE = re.compile(r"(?<!\w)_|_(?!\w)")


def clean(heading):
    """A heading as words: the label, emphasis and code marks removed."""
    return " ".join(EMPHASIS_UNDERSCORE.sub("", HEADING_MARKUP.sub("", heading)).split())


def chapter_paths():
    """Every chapter: the master's includes in reading order, then everything else."""
    ordered = [SRC_DIR / f"{stem}.md" for stem in master_includes()]
    rest = sorted(set(SRC_DIR.rglob("*.md")) - set(ordered))
    return [path for path in ordered + rest if path.exists()]


def body(text):
    """The text without its front matter, blank lines in its place so line numbers hold."""
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return "\n".join([""] * (index + 1) + lines[index + 1 :])
    return text


def fixmes(path):
    """[(section heading, text)] for every marker in one chapter, in reading order."""
    text = body(path.read_text(encoding="utf-8"))
    lines = text.split("\n")
    stem = path.stem
    number = NUMBERED.match(stem)
    title = None
    trail = []  # headings below the chapter's own, by level
    found = []
    headings = {}
    for lineno, line in prose_lines(text):
        match = HEADING.match(line)
        if match:
            level, words = len(match.group(1)), clean(match.group(2))
            if level == 1 and title is None:
                title = words
                continue
            trail = [(l, w) for l, w in trail if l < level] + [(level, words)]
            continue
        if FIXME.search(line):
            found.append((lineno, line, list(trail), title))
    chapter = " ".join(part for part in (number and number.group(1), title or stem) if part)
    out = []
    for lineno, line, under, _ in found:
        parts = [chapter] + [w for _, w in under]
        item = line.strip()
        if item.startswith(":") and lineno > 1:
            before = lines[lineno - 2].strip()
            if before:
                item = f"{before}\n{item}"
        out.append((" - ".join(parts), item))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("-o", "--output", type=Path, default=ROOT / "fixme.md")
    parser.add_argument("--stdout", action="store_true", help="print, write nothing")
    args = parser.parse_args()

    sections = []
    for path in chapter_paths():
        sections += fixmes(path)
    text = "# Fixme\n\n" + "".join(f"## {head}\n\n{item}\n\n" for head, item in sections)
    text = text.rstrip("\n") + "\n"
    if args.stdout:
        sys.stdout.write(text)
    else:
        args.output.write_text(text, encoding="utf-8")
        print(f"{len(sections)} fixme(s) -> {args.output}")


if __name__ == "__main__":
    main()
