"""Book cover for Ultimate Treatise.

Three renderings, chosen by flag (default --textbook):
  --textbook   7in x 10in trim, 100pt/in viewBox (the default)
  --pdf        8.5in x 11in page, 1in top/bottom margin, 1.25in left/right
  --bw         white background instead of yellow (combine with either size)
"""

import argparse

import drawsvg as draw

PT_PER_IN = 100

BLACK = "#000000"
BG_COLOR = "#ffdc52"
BG_BW = "#ffffff"
FONT = "Inter"

TITLE_SZ = 56
SUBTITLE_SZ = 32
AUTHOR_SZ = 48

# Offsets below are plain pixels measured against the rendered PNG
# (uv run preview.py), anchored to the page's own margins rather than
# computed from font metrics.
TITLE_Y_OFFSET = 48       # from top margin to title baseline
RULE_Y_OFFSET = 59        # from top margin to the rule
SUBTITLE_Y_OFFSET = 92    # from top margin to subtitle baseline
SUBTITLE_DESCENT = 7      # subtitle's ink below its own baseline
AUTHOR_Y_MARGIN_GAP = 5   # from bottom margin up to author baseline
AUTHOR_CAP_HEIGHT = 35    # author's ink above its own baseline

CIRCLE_DIAM_IN = 6


def build(width: float, height: float, margin_top: float, margin_bottom: float,
          margin_lr: float, bg: str) -> draw.Drawing:
    d = draw.Drawing(width, height, origin=(0, 0))

    d.append(draw.Rectangle(0, 0, width, height, fill=bg))

    title_y = margin_top + TITLE_Y_OFFSET
    rule_y = margin_top + RULE_Y_OFFSET
    subtitle_y = margin_top + SUBTITLE_Y_OFFSET
    subtitle_bottom = subtitle_y + SUBTITLE_DESCENT
    author_y = height - margin_bottom - AUTHOR_Y_MARGIN_GAP
    author_top = author_y - AUTHOR_CAP_HEIGHT
    circle_cy = round((subtitle_bottom + author_top) / 2)

    circle_r = CIRCLE_DIAM_IN * PT_PER_IN / 2
    d.append(draw.Circle(width / 2, circle_cy, circle_r, fill=BLACK))

    d.append(
        draw.Text(
            "ULTIMATE TREATISE",
            TITLE_SZ,
            width / 2,
            title_y,
            fill=BLACK,
            text_anchor="middle",
            font_family=FONT,
            font_weight="200",
            letter_spacing="5.4"
        )
    )

    d.append(
        draw.Line(
            margin_lr,
            rule_y,
            width - margin_lr,
            rule_y,
            stroke=BLACK,
            stroke_width=1,
        )
    )

    d.append(
        draw.Text(
            "Tips and Tactics for Ultimate Frisbee",
            SUBTITLE_SZ,
            width / 2,
            subtitle_y,
            fill=BLACK,
            text_anchor="middle",
            font_family=FONT,
            font_weight="700",
            letter_spacing="1.3"
        )
    )

    d.append(
        draw.Text(
            "Justin “Juice” Shacklette",
            AUTHOR_SZ,
            width / 2,
            author_y,
            fill=BLACK,
            text_anchor="middle",
            font_family=FONT,
            font_weight="200",
            letter_spacing="5.0"
        )
    )

    return d


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--textbook", action="store_true", help="7in x 10in (default)")
    size.add_argument("--pdf", action="store_true", help="8.5in x 11in")
    parser.add_argument("--bw", action="store_true", help="white background instead of yellow")
    parser.add_argument("--output", default="cover.svg", help="output filename (default: cover.svg)")
    args = parser.parse_args()

    if args.pdf:
        width, height = 8.5 * PT_PER_IN, 11 * PT_PER_IN
        margin_top = margin_bottom = 0.75 * PT_PER_IN
        # 0.875in: left/right padded past the textbook's 0.5in margin by
        # 1.5x the top/bottom's 0.25in pad -- pdf is 1.5in wider than the
        # textbook trim but only 1in taller, so lr pads more than tb.
        margin_lr = 0.875 * PT_PER_IN
    else:
        width, height = 7 * PT_PER_IN, 10 * PT_PER_IN
        margin_top = margin_bottom = margin_lr = 0.5 * PT_PER_IN

    bg = BG_BW if args.bw else BG_COLOR

    d = build(width, height, margin_top, margin_bottom, margin_lr, bg)
    d.save_svg(args.output)


if __name__ == "__main__":
    main()
