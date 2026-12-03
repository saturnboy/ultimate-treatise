#!/usr/bin/env bash
# Point docs/index.html and README.md at release v<VERSION>: the PDF and EPUB buttons,
# every version label, and (when given the files) the size shown under each button's
# arrow; and the README's four download links.
#
# Usage: .github/scripts/pagelinks.sh VERSION                 (e.g. 0.8, without the "v")
#        .github/scripts/pagelinks.sh VERSION PDF_FILE EPUB_FILE
#
# Run by the release workflow after it publishes, and safe to run again: the same
# arguments leave the files as they were. With only VERSION, the sizes already on the page
# are left alone. Sizes are written as x.xmb -- megabytes of a million bytes, the way
# macOS and most download dialogs count them.
#
# The page promises this script three things -- each download is one-line
# `<a ... href="..." data-asset="pdf|epub">` with href before data-asset, each version
# shown is `<span data-version>vX.Y</span>`, and each size is
# `<span ... data-size="pdf|epub">x.xmb</span>` -- so it can find them with sed instead
# of parsing HTML. If the page stops keeping that promise, the checks at the end fail
# the run rather than publishing dead links or a stale size.
#
# The README promises one thing: its four download links are plain markdown links to
# `.../releases/download/vX.Y/ultimate-treatise[-bw]-vX.Y.pdf|epub`. Each keeps its own
# variant and extension; only the version in the path and the file name changes.

set -euo pipefail

cd "$(dirname "$0")/../.."

if [ $# -ne 1 ] && [ $# -ne 3 ]; then
  echo "usage: $0 VERSION [PDF_FILE EPUB_FILE]" >&2
  exit 2
fi
version="$1"
case "$version" in
  *[!0-9.]* | "" ) echo "VERSION is digits and dots, like 0.8; got '$version'" >&2; exit 2 ;;
esac

html="docs/index.html"
base="https://github.com/saturnboy/ultimate-treatise/releases/download/v$version"
pdf="$base/ultimate-treatise-v$version.pdf"
epub="$base/ultimate-treatise-v$version.epub"

# A file's size as the page shows it. awk, not shell arithmetic: bash has no decimals.
size_mb() {
  [ -f "$1" ] || { echo "pagelinks: no such file: $1" >&2; exit 2; }
  awk -v bytes="$(wc -c < "$1")" 'BEGIN { printf "%.1fmb", bytes / 1000000 }'
}

size_args=()
if [ $# -eq 3 ]; then
  pdf_size="$(size_mb "$2")"
  epub_size="$(size_mb "$3")"
  size_args=(
    -e "s#(data-size=\"pdf\">)[^<]*#\1$pdf_size#"
    -e "s#(data-size=\"epub\">)[^<]*#\1$epub_size#"
  )
fi

# -i.bak, not bare -i: the one spelling GNU and BSD sed agree on. And
# `${size_args[@]+"${size_args[@]}"}`, not a bare "${size_args[@]}": bash 3.2 (macOS's
# /bin/bash) treats an empty array as unset under `set -u`.
sed -E -i.bak \
  -e "s#href=\"[^\"]*\"([^>]*data-asset=\"pdf\")#href=\"$pdf\"\1#" \
  -e "s#href=\"[^\"]*\"([^>]*data-asset=\"epub\")#href=\"$epub\"\1#" \
  -e "s#(<span data-version>)[^<]*#\1v$version#g" \
  ${size_args[@]+"${size_args[@]}"} \
  "$html"
rm -f "$html.bak"

# The README: its links keep their own variant (-bw) and extension, so one pattern
# retargets all four rather than naming each.
readme="README.md"
sed -E -i.bak \
  -e "s#(releases/download/)v[0-9.]+/(ultimate-treatise(-bw)?)-v[0-9.]+(\.(pdf|epub))#\1v$version/\2-v$version\4#g" \
  "$readme"
rm -f "$readme.bak"

fail=0
grep -qF "href=\"$pdf\"" "$html"  || { echo "pagelinks: no PDF link was set in $html" >&2; fail=1; }
grep -qF "href=\"$epub\"" "$html" || { echo "pagelinks: no EPUB link was set in $html" >&2; fail=1; }
grep -qF "<span data-version>v$version</span>" "$html" || { echo "pagelinks: no version label was set in $html" >&2; fail=1; }
# Nothing may still say a different version.
if grep -F "<span data-version>" "$html" | grep -vqF "<span data-version>v$version</span>"; then
  echo "pagelinks: a version label in $html still shows another version" >&2; fail=1
fi
if [ $# -eq 3 ]; then
  grep -qF "data-size=\"pdf\">$pdf_size</span>" "$html"   || { echo "pagelinks: no PDF size was set in $html" >&2; fail=1; }
  grep -qF "data-size=\"epub\">$epub_size</span>" "$html" || { echo "pagelinks: no EPUB size was set in $html" >&2; fail=1; }
fi
# The README: all four links present at this version, and none at another.
for name in ultimate-treatise ultimate-treatise-bw; do
  for ext in pdf epub; do
    grep -qF "($base/$name-v$version.$ext)" "$readme" \
      || { echo "pagelinks: no $name-v$version.$ext link was set in $readme" >&2; fail=1; }
  done
done
if grep -o 'releases/download/v[0-9.]*/' "$readme" | grep -vqxF "releases/download/v$version/"; then
  echo "pagelinks: a download link in $readme still points at another version" >&2; fail=1
fi
exit "$fail"
