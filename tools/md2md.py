#!/usr/bin/env python3
"""Build the markdown edition: every chapter, in book order, as one .md file.

The other editions render the prose; this one republishes it. The chapters already
are markdown, so there is no AST and no pandoc here -- the text is read, the parts
of this book's dialect that only its own builders understand are rewritten into
plain GitHub-flavored markdown, and the pieces are laid end to end:

  title     `# Ultimate Treatise` is the first line, then the subtitle, the byline
            and the version. No table of contents: a markdown viewer makes its own.
  pages     Praise, the dedication, the chapters, recommended reading, the
            acknowledgements, then the author page -- the order the master sets
            them in, from the same files, under the same titles (common.py).
  headings  Pushed down one level, so the book's title is the document's only
            `# `. A trailing `{#label}` attribute is dropped: nothing outside the
            builders reads it, and GitHub would print it.
  boxes     A ```info-box / tip-box / warning-box fence becomes a GitHub alert
            (`> [!NOTE]`, `> [!TIP]`, `> [!WARNING]`), and a ```pull-quote fence a
            plain blockquote. A footnote defined inside one is moved out below it,
            because a definition inside a quote is not a definition.
  defs      Pandoc's definition lists (`Term` over `: text`) have no GFM form, so
            each becomes a bullet: `- **Term** - text`.
  images    chapters/images/ is copied whole to out/images/, beside the file, and
            the markdown's own `images/x.svg` paths already point there. An image's
            `{width=42%}` attribute is dropped, for the same reason as a label.
  colors    The images are copied untouched. There is no achromatic markdown.

Two things fail the build rather than ship broken: a section link (`](#slug)`) that
no heading answers to, or that GitHub would send to a different chapter's heading
of the same name, and a footnote label defined in two places -- they were separate
documents until now, and `[^note]` only has to be unique within one.

Prose is left as written: ASCII quotes and `--` stay as they are in the source, since
a markdown viewer does not typeset them and the file reads fine without.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    ACKNOWLEDGEMENTS,
    ANCHOR_LINK,
    AUTHOR_BLURB_STEM,
    BOX_CLASSES,
    DEDICATION,
    FENCE,
    HEADING,
    IMAGE_DIR,
    MD_IMAGES_OUT,
    MD_OUT,
    PAGE_TITLES,
    PRAISE,
    PULL_QUOTE_CLASS,
    RECOMMENDED_READING,
    BuildError,
    anchor_id,
    book_meta,
    chapter_body,
    chapter_order,
    chapter_stem,
    prose_lines,
    show,
)

# What a box fence turns into. GitHub's alert syntax is the nearest thing plain
# markdown has to a callout, and a viewer that does not know it shows a quote whose
# first line says what kind -- which is still the right thing to read.
ALERTS = {"info-box": "NOTE", "tip-box": "TIP", "warning-box": "WARNING"}

# `[^label]: text`, and the indented lines that continue it.
FOOTNOTE_DEF = re.compile(r"^\[\^([^\]]+)\]:")
# Pandoc's attribute block after a heading (`{#sec:zone}`, `{-}`) or after an image
# (`{width=42%}`) -- no meaning to anyone but pandoc.
HEADING_ATTRS = re.compile(r"\s*\{[^}]*\}\s*$")
IMAGE_ATTRS = re.compile(r"(!\[[^\]]*\]\([^)]*\))\{[^}]*\}")
RAW_TYPST = re.compile(r"\{=typst\}")
DEFINITION = re.compile(r"^:\s+(.*\S)\s*$")


# =============================================================================
#  One file's text
# =============================================================================


def fence_language(line):
    """The first word after an opening fence's backticks: `info-box`, `python`, ''."""
    info = FENCE.match(line)
    rest = line.strip()[len(info.group(1)) :].strip() if info else ""
    return rest.split()[0].strip("{}.") if rest else ""


def closes(line, opening):
    marker = FENCE.match(line)
    return bool(marker) and marker.group(1)[0] == opening[0] and len(marker.group(1)) >= len(opening)


def quoted(lines):
    return ["> " + line if line.strip() else ">" for line in lines]


def box(language, inner):
    """A box or pull quote as a blockquote, with its footnote definitions hoisted out."""
    body, notes, i = [], [], 0
    while i < len(inner):
        if FOOTNOTE_DEF.match(inner[i]):
            notes.append(inner[i])
            i += 1
            while i < len(inner) and inner[i].startswith((" ", "\t")):
                notes.append(inner[i])
                i += 1
            continue
        body.append(inner[i])
        i += 1
    while body and not body[-1].strip():
        body.pop()
    head = [f"> [!{ALERTS[language]}]"] if language in ALERTS else []
    out = head + quoted(body)
    return out + ([""] + notes if notes else [])


def definitions(lines):
    """Pandoc definition lists as bullets; everything else as it came.

    A term is a line of its own, directly over a `: text` line. Anything indented
    under the definition stays under it.
    """
    out, i = [], 0
    while i < len(lines):
        if i + 1 < len(lines) and lines[i].strip() and not lines[i].startswith((":", "-", "*", ">", "#", "|", " ")):
            match = DEFINITION.match(lines[i + 1])
            if match:
                out.append(f"- **{lines[i].strip()}** - {match.group(1)}")
                i += 2
                continue
        out.append(lines[i])
        i += 1
    return out


def convert(text, origin):
    """One file's markdown, rewritten for a reader that only knows GFM."""
    out, prose = [], []

    def flush():
        out.extend(definitions(prose))
        prose.clear()

    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        marker = FENCE.match(line)
        if not marker:
            heading = HEADING.match(line)
            if heading and len(heading.group(1)) < 6:
                text_ = HEADING_ATTRS.sub("", heading.group(2))
                line = f"{heading.group(1)}# {text_}"
            prose.append(IMAGE_ATTRS.sub(r"\1", line))
            i += 1
            continue

        # A fence. Find its end first: what is inside is code, a box, or raw Typst,
        # and none of them is ordinary prose.
        flush()
        language = fence_language(line)
        end = i + 1
        while end < len(lines) and not closes(lines[end], marker.group(1)):
            end += 1
        inner = lines[i + 1 : end]
        if end >= len(lines):
            raise BuildError(f"{show(origin)}: the fence on line {i + 1} is never closed")
        if RAW_TYPST.search(line):
            # Same rule as the EPUB: raw Typst has no meaning here, so it is dropped
            # only when the author has said that is fine.
            if not any("epub-drop-ok" in row for row in inner):
                raise BuildError(
                    f"{show(origin)}: raw Typst on line {i + 1} has no markdown form\n"
                    "       mark it `// epub-drop-ok` if it can simply be left out"
                )
        elif language in BOX_CLASSES or language == PULL_QUOTE_CLASS:
            out.extend(box(language, inner))
        else:
            out.extend(lines[i : end + 1])
        i = end + 1
    flush()
    return "\n".join(out).strip()


# =============================================================================
#  The book
# =============================================================================


def page(path, title, level=2):
    """A front- or back-matter page: its title and its prose, or nothing if it has none."""
    if not path.is_file():
        return None
    body = convert(chapter_body(path), path)
    return f"{'#' * level} {title}\n\n{body}" if body else None


def title_block(book):
    return "\n\n".join(
        [
            f"# {book['title']}",
            f"**{book['subtitle']}**",
            f"by {book['author']}",
            f"Version {book['version']}",
        ]
    )


def check_book(sections):
    """Section links and footnote labels, over the whole document.

    `sections` is [(origin, text)]. The chapters were checked one at a time by the
    lint and by the other builders; this is the one place they sit in a single
    namespace, which is where GitHub resolves a link and where a repeated footnote
    label starts to matter.
    """
    owners, links, notes = {}, [], {}
    seen = {}  # GitHub's anchor for the nth heading of a name: base, base-1, base-2
    for origin, text in sections:
        for number, line in prose_lines(text):
            heading = HEADING.match(line)
            if heading:
                base = anchor_id(heading.group(2))
                count = seen.get(base, 0)
                seen[base] = count + 1
                owners.setdefault(base, []).append(origin)
                if count:
                    owners.setdefault(f"{base}-{count}", []).append(origin)
            for target in ANCHOR_LINK.findall(line):
                if ":" not in target:
                    links.append((origin, number, target))
            match = FOOTNOTE_DEF.match(line)
            if match:
                notes.setdefault(match.group(1), []).append(origin)

    problems = []
    for label, where in sorted(notes.items()):
        if len(where) > 1:
            names = ", ".join(sorted({show(w) for w in where}))
            problems.append(f"footnote [^{label}] is defined {len(where)} times ({names})")
    for origin, number, target in links:
        found = owners.get(target)
        if not found:
            problems.append(f"{show(origin)}:{number}: `#{target}` matches no heading")
        elif origin in found and found[0] != origin:
            problems.append(
                f"{show(origin)}:{number}: `#{target}` would land in {show(found[0])}, "
                "which has a heading of the same name first"
            )
        elif origin not in found and len(set(found)) > 1:
            problems.append(
                f"{show(origin)}:{number}: `#{target}` is ambiguous, "
                f"{len(set(found))} chapters have a heading of that name"
            )
    if problems:
        raise BuildError("the markdown edition would ship broken links:\n       " + "\n       ".join(problems))


def build(out_path=MD_OUT, images_out=MD_IMAGES_OUT):
    book = book_meta()
    chapters = chapter_order()
    stems = [chapter_stem(path) for path in chapters]
    split = stems.index(AUTHOR_BLURB_STEM) if AUTHOR_BLURB_STEM in stems else len(chapters)

    sections = [(None, title_block(book))]
    for path in (PRAISE, DEDICATION):
        text = page(path, PAGE_TITLES[path])
        if text:
            sections.append((path, text))
    for path in chapters[:split]:
        sections.append((path, convert(chapter_body(path), path)))
    for path in (RECOMMENDED_READING, ACKNOWLEDGEMENTS):
        text = page(path, PAGE_TITLES[path])
        if text:
            sections.append((path, text))
    for path in chapters[split:]:
        sections.append((path, convert(chapter_body(path), path)))

    check_book(sections)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n".join(text for _origin, text in sections) + "\n", encoding="utf-8")

    # Mirrored, not merged: a figure dropped from chapters/images/ should leave the
    # output too. Everything goes, referenced or not -- the folder is the book's.
    if images_out.exists():
        shutil.rmtree(images_out)
    count = 0
    if IMAGE_DIR.is_dir():
        # Not the editor and optimizer leftovers (tools/svgo.sh keeps a .bak beside
        # each figure it rewrites): the folder is the book's, its litter is not.
        shutil.copytree(IMAGE_DIR, images_out, ignore=shutil.ignore_patterns("*.bak", ".DS_Store"))
        count = sum(1 for p in images_out.rglob("*") if p.is_file())
    return out_path, len(chapters), count


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--output", type=Path, default=MD_OUT, help=f"default: {show(MD_OUT)}")
    ap.add_argument(
        "--images",
        type=Path,
        default=None,
        help="where chapters/images/ is copied; default: images/ beside the output, "
        "which is where the markdown's own paths point",
    )
    args = ap.parse_args()
    images = args.images or args.output.parent / "images"
    try:
        out_path, chapters, images_count = build(args.output, images)
    except BuildError as exc:
        sys.exit(f"FAIL {exc}")
    print(f"  ok {chapters} chapters, {images_count} images -> {show(out_path)}")


if __name__ == "__main__":
    main()
