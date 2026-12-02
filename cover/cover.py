# /// script
# requires-python = ">=3.12"
# dependencies = ["drawsvg==2.4.2"]
# ///
"""Book cover for Ultimate Treatise.

Three renderings, chosen by flag (default --textbook):
  --textbook   7in x 10in trim, 100pt/in viewBox (the default)
  --pdf        8.5in x 11in page, 1in top/bottom margin, 1.25in left/right
  --bw         white background instead of yellow (combine with either size)
  --art        just the triangle mesh, for the web page: no text, no background,
               a square viewBox; takes no size or palette flag
"""

import argparse
import math
import random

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
ART_PAD = 2               # --art: units of breathing room past the outermost jittered ring
COORD_DIGITS = 2          # decimals per mesh coordinate; 0.01 of a unit is far below a pixel

SEED = 1                  # fixes the triangles: random, but repeatable
RING_RADII = (0.45, 0.8, 1.0)  # as fractions of circle radius; the first is the core triangle
MIN_GAP_DEG = 100         # least angle between neighboring vertices
RADIAL_JITTERS = (0.05, 0.035, 0.02)  # per ring, as RING_RADII: a vertex's radius moves by up to this much (fraction of circle radius)
GAP_PT = 2.5              # black seam between neighboring triangles, in printed points
ROUNDINGS = (0.2, 0.2, 0.2)  # per ring, as RING_RADII: corner cut-back as a fraction of the edge
CONTROLS = (0.1, 0.1, 0.1)   # per ring: how far along each edge from the vertex the control points sit
MIN_TRI_ANGLE_DEG = 20    # no triangle gets a sharper corner than this
MAX_TRIES = 2000          # attempts at a ring before giving up on MIN_TRI_ANGLE_DEG
# Where the three outer points of a gap fall in it, as (low, high) fractions
# of the way from one parent to the next.
GAP_SPANS = ((0.1, 0.3), (0.4, 0.6), (0.7, 0.9))


def core_angles(rng: random.Random):
    """Three random angles (degrees), each pair >= MIN_GAP_DEG apart."""
    spare = 360 - 3 * MIN_GAP_DEG
    a, b = sorted(rng.uniform(0, spare) for _ in range(2))
    gaps = [MIN_GAP_DEG + a, MIN_GAP_DEG + b - a]
    angle = rng.uniform(0, 360)
    angles = []
    for gap in [0] + gaps:
        angle += gap
        angles.append(angle)
    return angles


def polar(cx: float, cy: float, r: float, deg: float):
    rad = math.radians(deg)
    return (cx + r * math.cos(rad), cy + r * math.sin(rad))


def min_interior_angle(pts) -> float:
    """Smallest interior angle of a triangle, in degrees."""
    smallest = 180.0
    for i in range(3):
        v, p, q = pts[i], pts[i - 1], pts[(i + 1) % 3]
        a1 = math.atan2(p[1] - v[1], p[0] - v[0])
        a2 = math.atan2(q[1] - v[1], q[0] - v[0])
        diff = abs(math.degrees(a1 - a2)) % 360
        smallest = min(smallest, diff if diff <= 180 else 360 - diff)
    return smallest


def sample_gap(rng: random.Random):
    """Where the three outer points fall in a gap between two parents, as
    fractions of it: the left parent's second child, the in-between point, the
    right parent's first child."""
    return tuple(rng.uniform(*span) for span in GAP_SPANS)


def gap_triangles(r_in, r_out, a, b, gap, fracs):
    """The three triangles that lie wholly inside one gap, parents at angles a, b."""
    ka, m, kb = (a + f * gap for f in fracs)
    A, B = polar(0, 0, r_in, a), polar(0, 0, r_in, b)
    ka, m, kb = (polar(0, 0, r_out, x) for x in (ka, m, kb))
    return [[A, B, m], [A, ka, m], [B, m, kb]]


def next_ring(rng: random.Random, r_in: float, r_out: float, ring):
    """Triangulate the band from one ring of vertices out to the next.

    Every parent gets two children and every gap between parents an in-between
    point, all on the outer ring, with 4 triangles per parent:
      parent + its two children         (one straddles two gaps)
      the gap's two parents + in-between point
      a parent + its nearer child + in-between point, once per side
    Returns the outer ring's angles and the triangles as angle triples
    [(r, deg), ...] ready for drawing.
    """
    n = len(ring)
    gaps = [(ring[(i + 1) % n] - ring[i]) % 360 for i in range(n)]
    fracs = [None] * n

    def resample(i):
        for _ in range(MAX_TRIES):
            fracs[i] = sample_gap(rng)
            tris = gap_triangles(r_in, r_out, ring[i], ring[i] + gaps[i], gaps[i], fracs[i])
            if all(min_interior_angle(t) >= MIN_TRI_ANGLE_DEG for t in tris):
                return
        raise RuntimeError("no gap fits a triangle with every angle >= %s deg" % MIN_TRI_ANGLE_DEG)

    def straddle(i):
        """Parent i with its first child (in gap i-1) and second child (in gap i)."""
        first = ring[i - 1] + fracs[i - 1][2] * gaps[i - 1]
        second = ring[i] + fracs[i][0] * gaps[i]
        return [polar(0, 0, r_in, ring[i]), polar(0, 0, r_out, first),
                polar(0, 0, r_out, second)]

    bad = set(range(n))
    for _ in range(MAX_TRIES):
        for i in bad:
            resample(i)
        bad = set()
        for i in range(n):
            if min_interior_angle(straddle(i)) < MIN_TRI_ANGLE_DEG:
                bad |= {i, (i - 1) % n}
        if not bad:
            break
    else:
        raise RuntimeError("no triangulation with every angle >= %s deg" % MIN_TRI_ANGLE_DEG)

    outer, tris = [], []
    for i in range(n):
        a, b, gap = ring[i], ring[i] + gaps[i], gaps[i]
        ka, m, kb = (a + f * gap for f in fracs[i])
        outer += [ka, m, kb]
        first = ring[i - 1] + fracs[i - 1][2] * gaps[i - 1]
        tris += [
            [(r_in, a), (r_out, first), (r_out, ka)],
            [(r_in, a), (r_in, b), (r_out, m)],
            [(r_in, a), (r_out, ka), (r_out, m)],
            [(r_in, b), (r_out, m), (r_out, kb)],
        ]
    return outer, tris


def inset(pts, dist: float):
    """Move every edge of a triangle `dist` inward, keeping its shape: a scaling
    about the incenter by (inradius - dist) / inradius."""
    A, B, C = pts
    a, b, c = math.dist(B, C), math.dist(A, C), math.dist(A, B)
    perimeter = a + b + c
    ix = (a * A[0] + b * B[0] + c * C[0]) / perimeter
    iy = (a * A[1] + b * B[1] + c * C[1]) / perimeter
    area = abs((B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])) / 2
    k = 1 - dist * perimeter / (2 * area)   # inradius = 2 * area / perimeter
    return [(ix + k * (x - ix), iy + k * (y - iy)) for x, y in pts]


def rounded_triangle(pts, rounding: float, control: float, fill: str) -> draw.Path:
    """Each corner is a cubic bezier cut back `rounding` along both edges, with a
    control point `control` along each edge from the vertex (0 is the vertex itself).
    Coordinates are written to COORD_DIGITS decimals, which keeps the SVG small."""
    pts = inset(pts, GAP_PT / 2 * PT_PER_IN / 72)

    def toward(p, q, t):
        return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))

    def out(p):
        return tuple("%.*f" % (COORD_DIGITS, v) for v in p)

    path = draw.Path(fill=fill)
    n = len(pts)
    for i, v in enumerate(pts):
        prev, nxt = pts[i - 1], pts[(i + 1) % n]
        enter = out(toward(v, prev, rounding))
        if i == 0:
            path.M(*enter)
        else:
            path.L(*enter)
        path.C(*out(toward(v, prev, control)), *out(toward(v, nxt, control)),
               *out(toward(v, nxt, rounding)))
    path.Z()
    return path


def draw_mesh(d: draw.Drawing, cx: float, cy: float) -> None:
    """The triangle mesh, centered on (cx, cy). Shared by the printed cover and --art."""
    circle_r = CIRCLE_DIAM_IN * PT_PER_IN / 2

    rng = random.Random(SEED)

    # Its own stream, so the jitter never shifts the angles the mesh is built from.
    jitter_rng = random.Random(SEED)
    jitter_for = dict(zip(RING_RADII, RADIAL_JITTERS))
    jittered = {}

    def xy(r, deg):
        """A vertex's position; the same (r, deg) is jittered once, so triangles sharing it still meet."""
        # Angles run past 360 as a ring wraps, so key on the angle mod 360.
        key = (r, round(deg % 360, 6) % 360)
        if key not in jittered:
            jittered[key] = r + jitter_rng.uniform(-jitter_for[r], jitter_for[r])
        return polar(cx, cy, jittered[key] * circle_r, deg)

    # Each ring out is triangulated against the one inside it, starting from
    # the core triangle.
    r = RING_RADII[0]
    ring = core_angles(rng)
    d.append(rounded_triangle([xy(r, a) for a in ring], ROUNDINGS[0], CONTROLS[0], BLACK))
    for r_next, rounding, control in zip(RING_RADII[1:], ROUNDINGS[1:], CONTROLS[1:]):
        ring, tris = next_ring(rng, r, r_next, ring)
        for tri in tris:
            d.append(rounded_triangle([xy(*v) for v in tri], rounding, control, BLACK))
        r = r_next


def build_art() -> draw.Drawing:
    """Just the triangle mesh: no background, no text, a tight square viewBox.

    For the web page, which sets the title, subtitle and byline in HTML and draws
    this as a CSS mask in the page's text color. The outermost vertices sit at the
    largest ring radius plus its jitter, and the rounded corners only cut inside them.
    """
    reach = CIRCLE_DIAM_IN * PT_PER_IN / 2 * max(r + j for r, j in zip(RING_RADII, RADIAL_JITTERS))
    half = math.ceil(reach) + ART_PAD
    d = draw.Drawing(2 * half, 2 * half, origin=(0, 0))
    draw_mesh(d, half, half)
    return d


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

    draw_mesh(d, width / 2, circle_cy)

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
    parser.add_argument("--art", action="store_true",
                        help="the triangle mesh alone: no text, no background, square viewBox")
    parser.add_argument("--output", default="cover.svg", help="output filename (default: cover.svg)")
    args = parser.parse_args()

    if args.art:
        if args.pdf or args.textbook or args.bw:
            parser.error("--art takes no size or palette flags")
        build_art().save_svg(args.output)
        return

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
