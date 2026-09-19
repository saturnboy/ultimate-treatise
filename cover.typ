// =============================================================================
//  Ultimate Treatise -- the cover
// =============================================================================
//
//  One cover, two uses. ultimate-treatise.typ imports `cover-page` and hands it
//  to bookly as the title page; compiled directly, this file renders that same
//  page and nothing else, which is how the EPUB gets its cover image:
//
//      typst compile --input variant=color --pages 1 --format png cover.typ
//
//  An `#import` takes only the bindings out of a file -- the top-level content
//  below, and the page geometry it sets, stay here -- so the master gets the
//  definition without a stray cover leaking into the book.
//
//  It lives in its own file so that rendering the cover does not need the
//  chapters. `./build.sh epub` never translates the markdown to Typst, and the
//  cover would otherwise have dragged the whole print pipeline into the one
//  edition that has no use for it -- and would have failed on a half-written
//  chapter that pandoc could have read perfectly well.
//
//  The artwork itself -- title, subtitle, byline, the circle -- is drawn by
//  cover/cover.py, one SVG per trim/palette combination, which build.sh renders
//  before Typst ever sees this file (`render_cover` in build.sh). This file's
//  only job is to place that art on a page sized to match: `geometry`, from
//  helpers.typ, already carries the right width and height for `variant`,
//  because cover.py was told to draw at that same size.
// =============================================================================

// The variant (for the trim and the file name) and the page geometry, from the
// one place both this file and the master read them.
#import "helpers.typ": *

#let cover-art = "/build/cover/cover-" + variant + ".svg"

#let cover-page = {
  set page(
    width: geometry.width,
    height: geometry.height,
    margin: 0pt,
    header: none,
    footer: none,
    numbering: none,
  )
  std.image(cover-art, width: 100%, height: 100%)
}

// Rendered only when this file is compiled on its own; discarded on import.
#cover-page
