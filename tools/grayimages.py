#!/usr/bin/env python3
"""Mirror chapters/images/ into build/images-bw/, desaturated.

The `bw` PDF is achromatic by definition, and the palette in helpers.typ takes
care of every rule, tint and heading -- but not the figures. An image is a file
Typst embeds as it finds it, so a matplotlib plot in matplotlib's blues puts a
color plate back on the press for one figure, and a color headshot does the same
on the author page.

This writes the gray copy the `bw` build reads. Nothing rewrites paths: the
generated chapters call `image-path(...)` from helpers.typ, which points at this
tree when the variant is `bw` and at chapters/images/ otherwise. So one
translation of the markdown serves all three PDFs, and this mirror is the only
thing that has to exist before the black-and-white one compiles.

    tools/grayimages.py             # mirror what changed
    tools/grayimages.py --force     # rewrite everything
    tools/grayimages.py --quiet     # report only what was written

SVGs are desaturated by relative luminance; rasters go through
`magick -colorspace Gray`. Without ImageMagick installed the raster is copied in
color and the run says so -- see common.gray_copy.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    GRAY_DIR,
    IMAGE_DIR,
    BuildError,
    gray_copy,
    show,
)


def mirror(force=False):
    """Desaturate every image under chapters/images/. Returns (written, colored).

    `colored` counts the files that could not be desaturated -- rasters with no
    ImageMagick to convert them -- so the caller can say how honest the edition
    is rather than leaving it to a warning nobody reads twice.
    """
    written, colored = [], []
    if not IMAGE_DIR.is_dir():
        return written, colored

    # What gray *means* is code, so a change to it invalidates the mirror the same
    # way an edited figure does -- md2typst.py treats its own sources as
    # dependencies for exactly this reason. Without it, editing grayscale_svg would
    # leave every existing copy behind and the bw edition would ship the old ink.
    here = Path(__file__).resolve()
    code = max(
        path.stat().st_mtime for path in (here, here.parent / "common.py") if path.exists()
    )

    for src in sorted(IMAGE_DIR.rglob("*")):
        if not src.is_file() or src.name.startswith("."):
            continue
        dest = GRAY_DIR / src.relative_to(IMAGE_DIR)
        stale = (
            force
            or not dest.exists()
            or dest.stat().st_mtime < max(src.stat().st_mtime, code)
        )
        if not stale:
            continue
        if not gray_copy(src, dest):
            colored.append(dest)
        written.append(dest)
    return written, colored


def prune():
    """Drop mirrored files whose source is gone, so a rename cannot ship twice."""
    dropped = []
    if not GRAY_DIR.is_dir():
        return dropped
    for dest in sorted(GRAY_DIR.rglob("*")):
        if dest.is_file() and not (IMAGE_DIR / dest.relative_to(GRAY_DIR)).is_file():
            dest.unlink()
            dropped.append(dest)
    return dropped


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--force", action="store_true", help="rewrite unconditionally")
    ap.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="report only the files that were written",
    )
    ap.add_argument("--clean", action="store_true", help="remove the mirror first")
    args = ap.parse_args()

    if args.clean and GRAY_DIR.exists():
        shutil.rmtree(GRAY_DIR)

    try:
        written, colored = mirror(force=args.force)
        dropped = prune()
    except BuildError as exc:
        sys.exit(f"FAIL {exc}")

    for dest in written:
        print(f"  ok {show(dest)}" + ("  (still color)" if dest in colored else ""))
    for dest in dropped:
        print(f"  rm {show(dest)} -- source is gone")
    if not written and not dropped and not args.quiet:
        print(f"  ok {show(GRAY_DIR)} is up to date")


if __name__ == "__main__":
    main()
