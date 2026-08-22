#!/usr/bin/env python3
"""Fold curly quotes in the book's markdown back to ASCII.

The chapters are written in plain ASCII on purpose -- `"`, `'`, `--`, `---` -- and
Typst produces the real glyphs at render time (see tools/README.md, transform 1).
Smart quotes get in anyway: pasted from a browser, retyped in an editor with
substitution on, dictated. In the source they are invisible, so nothing catches
them by eye. This folds them back:

    U+201C U+201D U+201E U+201F  ->  "
    U+2018 U+2019 U+201A U+201B  ->  '

The mapping is spelled in code points rather than glyphs on purpose: the glyphs
themselves are in QUOTES below, where they have to be, and a docstring full of
them is exactly the thing this script exists to remove.

Code is left alone, the same bargain md2typst.py makes: a curly quote inside a
code span or a fenced block was put there to be *shown*, so it survives. Nothing
else is touched either -- an ellipsis, a dash or a prime is a different question
from a quote -- but the ones seen are reported rather than silently left.

    tools/fixquotes.py              # fix chapters/**/*.md
    tools/fixquotes.py --dry-run    # report, change nothing
    tools/fixquotes.py chapters/3-offense.md

Exit status is 0 when the markdown is clean or was cleaned, and 1 when --dry-run
found work to do, so it can gate a build or a commit. tools/lint.py imports
`fold` for the same check with line numbers, and the /fix-quotes skill runs this
script, so the mapping above lives in exactly one place.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "chapters"

QUOTES = {
    "“": '"',  # left double
    "”": '"',  # right double
    "„": '"',  # double low-9
    "‟": '"',  # double high-reversed-9
    "‘": "'",  # left single
    "’": "'",  # right single, the one an apostrophe usually becomes
    "‚": "'",  # single low-9
    "‛": "'",  # single high-reversed-9
}

FOLD = str.maketrans(QUOTES)

# Typography that is not a quote and not this script's business. Reported so a
# stray one does not sit in the markdown unnoticed, but never rewritten: `...`
# and `--` are the ASCII forms Typst folds, and a prime is not a quote at all --
# Typst already sets 20" as an inch mark rather than a quotation.
OTHER = {
    "–": "en dash",
    "—": "em dash",
    "…": "ellipsis",
    "′": "prime",
    "″": "double prime",
    "«": "guillemet",
    "»": "guillemet",
}

# A run of backticks and everything through the matching run: markdown's inline
# code span. The delimiters have to be the same length, so ``a ` b`` is one span
# rather than two.
CODE_SPAN = re.compile(r"(?P<ticks>`+)(?P<code>.*?)(?P=ticks)")

FENCE = re.compile(r"^\s*(?P<marker>```+|~~~+)")


def fold_line(line):
    """(line with ASCII quotes outside code spans, how many were folded)."""
    out, folded, pos = [], 0, 0
    for span in CODE_SPAN.finditer(line):
        prose = line[pos : span.start()]
        folded += sum(prose.count(char) for char in QUOTES)
        out.append(prose.translate(FOLD))
        out.append(span.group(0))
        pos = span.end()
    prose = line[pos:]
    folded += sum(prose.count(char) for char in QUOTES)
    out.append(prose.translate(FOLD))
    return "".join(out), folded


def fold(text):
    """(text with ASCII quotes, [(line number, how many folded), ...]).

    Fenced code is skipped whole. The per-line detail is what lint.py reports;
    this script only needs the total, and sums it.
    """
    out, hits, fence = [], [], None
    for number, line in enumerate(text.split("\n"), start=1):
        marker = FENCE.match(line)
        if fence is not None:
            # Inside a fence, the only line that matters is the one that closes
            # it: same character, and at least as long as the one that opened it.
            if marker and marker["marker"][0] == fence[0] and len(marker["marker"]) >= len(fence):
                fence = None
            out.append(line)
            continue
        if marker:
            fence = marker["marker"]
            out.append(line)
            continue
        line, count = fold_line(line)
        out.append(line)
        if count:
            hits.append((number, count))
    return "\n".join(out), hits


def show(path):
    """Path relative to the project root when possible, else absolute."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def note(counts):
    """The one-line report of typography this script leaves as it found it."""
    if not counts:
        return None
    parts = []
    for char, count in counts.items():
        name = OTHER[char]
        plural = "s" if count > 1 and not name.endswith("s") else ""
        parts.append(f"{count} {name}{plural}")
    return "note: left as written, not quotes: " + ", ".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sources", nargs="*", type=Path, help="specific .md files")
    ap.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="report what would change and write nothing (exit 1 if anything would)",
    )
    args = ap.parse_args()

    sources = [p.resolve() for p in args.sources] or sorted(SRC_DIR.rglob("*.md"))
    if not sources:
        sys.exit(f"no markdown found under {show(SRC_DIR)}")

    total, changed, others = 0, 0, {}
    for src in sources:
        if not src.is_file():
            sys.exit(f"no such file: {show(src)}")
        text = src.read_text(encoding="utf-8")
        folded, hits = fold(text)
        count = sum(n for _, n in hits)
        for char in OTHER:
            if char in folded:
                others[char] = others.get(char, 0) + folded.count(char)
        if count == 0:
            print(f"skip {show(src)} -- clean")
            continue
        total += count
        changed += 1
        if not args.dry_run:
            src.write_text(folded, encoding="utf-8")
        print(f"fold {show(src)} -- {count} quote{'s' if count > 1 else ''}")

    summary = note(others)
    if summary:
        print(summary)

    if not total:
        print(f"nothing to fold in {len(sources)} file(s)")
        return
    if args.dry_run:
        print(f"{total} quote(s) to fold in {changed} file(s); nothing written")
        sys.exit(1)
    print(f"{total} quote(s) folded in {changed} file(s)")


if __name__ == "__main__":
    main()
