#!/usr/bin/env bash
# Build the book: markdown -> typst -> pdf, markdown -> pandoc -> epub, and
# markdown -> markdown (one file).
#
# Usage: ./build.sh [target] [args...]      -- with no target, builds `all`
#
#   color     the canonical edition: US Letter, full color,   out/<book>.pdf
#             single-sided so there are no blank pages to scroll past
#   bw        the same pages, achromatic throughout,           out/<book>-bw.pdf
#             figures included -- they are desaturated first
#   book      the print edition: 7x10 textbook trim,           out/<book>-book.pdf
#             double-sided, chapters opening on a recto
#   epub      reflowable, with the print cover,               out/<book>.epub
#   epub-bw   the same, achromatic throughout,                 out/<book>-bw.epub
#   md        one markdown file with its images/ beside it,    out/<book>.md
#             full color, no table of contents
#   all       all six, sharing one build date
#   release   `all` from a wiped tree, and gated: strict lint, the tests, and the
#             achromatic PDF read back for any ink that is not gray
#   watch     rebuild the color PDF while you write, prose included
#   lint      check the markdown for what is invisible in the source: lists
#             flattened by a missing blank line, pasted smart quotes, an unclosed
#             quotation, an unknown front-matter key, a missing image
#   test      the build's own tests: unit asserts, a golden file per transform, a
#             Typst compile of each result, and the per-variant image mapping
#   clean     empty build/ and out/, leaving the directories themselves
#   help      print this list (also -h, --help)
#
# Trailing args are passed through: to tools/md2typst.py for the build targets
# (e.g. `./build.sh all --force`), to tools/lint.py for `lint` (e.g. `--strict`),
# to tools/test.py for `test` (e.g. `--update`, or a case-name filter). `release`
# takes none: what it runs is the point of it.
#
# Needs typst, pandoc, imagemagick, uv and python3 -- see README.md. The EPUB goes
# through Typst only for its cover; everything else about it is pandoc's.

set -euo pipefail

cd "$(dirname "$0")"

# The comment block above *is* the help, printed by stripping its `# ` markers --
# the same bargain every tool in tools/ makes by handing its own docstring to
# argparse. One list of targets, and it is the one a reader of the source meets
# first, so it cannot fall out of step with a second copy written for the terminal.
usage() {
  awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"
}

# `<book>` above is the book's file-name stem, which lives in tools/common.py as
# SLUG and nowhere else. Asking for it costs one interpreter start and is the
# difference between renaming the book in one place and finding every script that
# had memorized its name.
BASENAME="$(python3 -c 'import sys; sys.path.insert(0, "tools"); from common import SLUG; print(SLUG)')"
MASTER="$BASENAME.typ"
BUILD_DIR="build"
OUT_DIR="out"
TARGET="${1:-all}"
[ $# -gt 0 ] && shift

mkdir -p "$OUT_DIR"

# Empty a directory without removing it. Both of these are generated wholesale, so
# `clean` is about their contents -- and the directories themselves are worth
# keeping, because an editor pane, a shell that is cd'd into out/, or a PDF viewer
# watching a file all lose their footing when the directory underneath them is
# replaced rather than emptied.
#
# `find -mindepth 1 -delete` rather than `rm -rf "$dir"/*`: a glob misses dotfiles,
# and expands to a literal `build/*` when there is nothing to match. The mkdir first
# is what lets `clean` mean "empty and present" on a tree that never had one.
empty_dir() {
  local dir="$1"
  mkdir -p "$dir"
  find "$dir" -mindepth 1 -delete
}

# One build date for every edition in this run. Both builders format it with their
# own month-name table -- neither Typst nor a bare strftime gives a
# locale-independent month name -- so what has to be shared is the *value*, and
# only ISO 8601 travels safely. Without it each side would call the clock itself,
# and a build that crosses midnight, or a single target rebuilt the next morning,
# would date the editions differently.
BOOK_DATE="$(date +%Y-%m-%d)"

# Advisory during a build: a draft with an unbalanced quote in it should still
# compile. It runs anyway, and first, because what it finds is invisible in the
# source -- a list flattened by a missing blank line, a pasted smart quote, an
# unclosed quotation -- and easy to miss in a finished PDF too. `./build.sh lint`
# is the gating version, and takes --strict.
lint_report() {
  echo "==> linting markdown"
  python3 tools/lint.py || true
}

translate() {
  echo "==> translating markdown"
  python3 tools/md2typst.py "$@"
}

# The canonical color edition keeps the bare filename; others are suffixed --
# the PDFs and the EPUB both name themselves this way.
out_for() {
  if [ "$1" = "color" ]; then
    echo "$OUT_DIR/$BASENAME.$2"
  else
    echo "$OUT_DIR/${BASENAME}-$1.$2"
  fi
}
pdf_for() { out_for "$1" pdf; }
epub_for() { out_for "$1" epub; }

# The cover artwork -- title, subtitle, byline, the circle -- is drawn by
# cover/cover.py as an SVG, one file per trim/palette combination; cover.typ only
# places that file on a page sized to match (see cover.typ). cover/ is its own uv
# project (like the notebook projects under */), so this shells out rather than
# importing anything -- tools/ stays stdlib-only regardless of what draws the cover.
COVER_DIR="$BUILD_DIR/cover"

render_cover() {
  local variant="$1" svg args
  svg="$COVER_DIR/cover-$variant.svg"
  case "$variant" in
    color) args=(--pdf) ;;
    bw)    args=(--pdf --bw) ;;
    book)  args=() ;;
  esac
  mkdir -p "$COVER_DIR"
  echo "==> rendering cover art ($variant) -> $svg"
  # `${args[@]+"${args[@]}"}` rather than a bare `"${args[@]}"`: bash 3.2 (macOS's
  # /bin/bash) treats an empty array as unset under `set -u` and this script's
  # `set -euo pipefail` would abort on the "book" variant, whose args is empty.
  #
  # Split across three lines rather than one `(cd cover && ...)`: a single line
  # here that starts with two spaces and ends with a bare `)` reads exactly like
  # a `case` arm to tools/test.py's usage_tests(), which greps build.sh for
  # `^  (.+)\)$` to find them. That false match cost nothing to catch here and
  # would have taken a while to explain from the failure message alone.
  (
    cd cover
    uv run cover.py ${args[@]+"${args[@]}"} --output "$OLDPWD/$svg"
  )
}

compile_variant() {
  local name="$1" pdf
  pdf="$(pdf_for "$name")"
  # The achromatic edition reads a desaturated mirror of chapters/images/ rather
  # than the images themselves -- helpers.typ points `image` at it when the
  # variant is bw -- so the mirror has to exist before Typst runs. The color
  # editions read the originals and need none of this.
  if [ "$name" = "bw" ]; then
    echo "==> desaturating images"
    python3 tools/grayimages.py
  fi
  render_cover "$name"
  echo "==> compiling $name -> $pdf"
  typst compile --root . --input "variant=$name" --input "date=$BOOK_DATE" "$MASTER" "$pdf"
}

# The EPUB skips Typst for its *text*: pandoc reads the same markdown and writes
# the book directly, so it needs neither the translate nor the mirror step. The
# cover is the exception. A reflowable book has no title page, and a reader shows a
# cover image on the shelf, so the print cover is rendered to PNG and handed to
# pandoc -- the same variant's cover as the edition being built, one PNG each.
#
# cover.typ, not the master: the cover lives in its own file precisely so that this
# render needs no chapters. Rendering from the master would have dragged the whole
# print pipeline into the one edition that has no use for it, and would fail on a
# half-written chapter that pandoc could read perfectly well.
#
# 300 ppi so the tile is sharp on a retina shelf and still fits in ~100 KB.
COVER_SRC="cover.typ"

compile_epub() {
  local variant="$1" cover out
  cover="$COVER_DIR/epub-cover-$variant.png"
  out="$(epub_for "$variant")"
  render_cover "$variant"
  echo "==> rendering cover ($variant) -> $cover"
  typst compile --root . \
    --input "variant=$variant" --input "date=$BOOK_DATE" \
    --pages 1 --format png --ppi 300 \
    "$COVER_SRC" "$cover"
  echo "==> compiling epub ($variant) -> $out"
  python3 tools/md2epub.py \
    --date "$BOOK_DATE" \
    --cover "$cover" \
    --variant "$variant" \
    --output "$out"
}

# The markdown edition is text and a folder of figures: no Typst, no cover, and
# no variant, because there is no achromatic markdown. It writes out/<book>.md and
# mirrors chapters/images/ to out/images/ beside it.
compile_md() {
  echo "==> compiling markdown -> $OUT_DIR/$BASENAME.md"
  python3 tools/md2md.py --output "$OUT_DIR/$BASENAME.md"
}

case "$TARGET" in
  color | bw | book)
    lint_report
    translate "$@"
    compile_variant "$TARGET"
    ;;
  epub)
    lint_report
    compile_epub color
    ;;
  epub-bw)
    lint_report
    compile_epub bw
    ;;
  md)
    lint_report
    compile_md
    ;;
  all)
    lint_report
    translate "$@"
    for v in color bw book; do compile_variant "$v"; done
    for v in color bw; do compile_epub "$v"; done
    compile_md
    ;;
  release)
    # What `all` does, plus everything a release should not take on trust.
    #
    # Three things are different. The lint *gates* rather than reports, because a
    # FIXME or an orphaned chapter is fine in a draft and not in a release. The tree
    # is rebuilt from nothing, because the fastest way to ship last week's chapter is
    # to trust an mtime. And the achromatic PDF is inspected afterwards for ink no
    # palette can account for -- the one check that reads the artifact instead of the
    # sources, which is what makes it worth running (tools/inkcheck.py).
    #
    # Order is fail-fast: the two cheap checks come before five builds.
    version="$(python3 -c 'import sys; sys.path.insert(0, "tools"); from common import book_meta; print(book_meta()["version"])')"
    echo "==> release v$version"

    echo "==> checking markdown (strict: warnings fail too)"
    python3 tools/lint.py --strict

    echo "==> running the tests"
    python3 tools/test.py

    echo "==> rebuilding every edition from a clean tree"
    empty_dir "$BUILD_DIR"
    empty_dir "$OUT_DIR"
    translate --force
    for v in color bw book; do compile_variant "$v"; done
    for v in color bw; do compile_epub "$v"; done
    compile_md

    echo "==> checking the achromatic edition for color"
    python3 tools/inkcheck.py "$(pdf_for bw)"

    echo "==> release v$version is built and checked"
    ;;
  watch)
    lint_report
    translate "$@"
    render_cover color
    # Two watchers: typst's own for the .typ tree, and a poll loop for the
    # markdown, because the thing an author edits all day is the prose. A loop
    # rather than fswatch or entr, neither of which is installed: the translator is
    # mtime-guarded and takes about a second on the whole book, so re-running it
    # every second costs nothing and adds no dependency. --quiet keeps it silent
    # until a file actually changes.
    echo "==> watching chapters/ and $MASTER"
    while true; do
      sleep 1
      python3 tools/md2typst.py --quiet || true
    done &
    translator=$!
    trap 'kill "$translator" 2>/dev/null || true' EXIT INT TERM
    typst watch --root . --input "variant=color" --input "date=$BOOK_DATE" "$MASTER" "$(pdf_for color)"
    ;;
  lint)
    python3 tools/lint.py "$@"
    ;;
  test)
    python3 tools/test.py "$@"
    ;;
  clean)
    echo "==> emptying $BUILD_DIR/ and $OUT_DIR/"
    empty_dir "$BUILD_DIR"
    empty_dir "$OUT_DIR"
    ;;
  help | -h | --help)
    usage
    exit 0
    ;;
  *)
    # The list of targets goes to stderr with the mistake, rather than a bare
    # "unknown target" that leaves you running the script again to find out what it
    # accepts.
    echo "unknown target: $TARGET" >&2
    echo >&2
    usage >&2
    exit 2
    ;;
esac

echo "==> done"
