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
// =============================================================================

// The variant (for the trim), the palette, and the book's identity, all from the
// one place both this file and the master read them.
#import "helpers.typ": *

// bookly's own default-title-page hardcodes A4, which would leave one stray A4
// sheet in an otherwise US Letter book, so we supply our own. bookly has no
// subtitle *style* hook either -- its book-title-page just sets sizes inline
// (title 3em, subtitle 1.75em, author 1.5em) -- so the hierarchy is ours to set.
// Title, subtitle and byline are separated on four axes at once (size, weight,
// color, and the rule) so none of them reads as the same kind of thing.
#let cover-page = {
  set page(
    ..geometry,
    header: none,
    footer: none,
    numbering: none,
  )
  // The book's face and body size, so a cover rendered from this file on its own
  // matches the one bookly sets from the same values. Every size below is an em,
  // which is exactly why the base font cannot be left to the default.
  set text(font: book-fonts.body, size: book-fonts.size)
  set align(center + horizon)
  block(width: 100%)[
    #text(size: 3em, fill: palette.primary, weight: "bold")[#book-title]
    #v(0.75em)
    #line(length: 38%, stroke: 0.8pt + palette.primary)
    #v(0.75em)
    #text(size: 1.75em, fill: luma(20%))[#book-subtitle]
    #v(3.2em)
    #text(size: 1.2em, fill: luma(35%), tracking: 0.05em)[#book-author]
    #v(0.55em)
    #text(size: 0.9em, fill: luma(55%))[
      v#book-version #h(0.4em) · #h(0.4em) #book-date
    ]
  ]
}

// Rendered only when this file is compiled on its own; discarded on import.
#cover-page
