# Ultimate Treatise

A mathy book about the tips and tactics of ultimate frisbee.

## Releases

Every release is 5 outputs:

- **color** - your standard PDF
- **black & white** - best for printing
- **book** - sized for a 7x10 textbook
- **epub** - for your e-reader, color
- **epub (black & white)** - for your e-reader, achromatic

Download the book from [Releases](https://github.com/saturnboy/ultimate-treatise/releases/latest)!

## Contents

Read the raw book markdown content:

1. [Ch 1 - Intro](chapters/1-intro.md)
2. [Ch 2 - Jumpstart](chapters/2-jumpstart.md)
3. [Ch 3 - Offense](chapters/3-offense.md)
4. [Ch 4 - Defense](chapters/4-defense.md)
5. [Ch 5 - Player Performance](chapters/5-player-performance.md)
6. [Ch 6 - Coaching](chapters/6-coaching.md)
7. [Ch 7 - Team Building](chapters/7-team-building.md)

Also:
- [Dedication](chapters/dedication.md)
- [Praise](chapters/book-praise.md)
- [Recommended Reading](chapters/recommended-reading.md)
- [Acknowledgements](chapters/acknowledgements.md)
- [Author Blurb](chapters/author-blurb.md)

## Analysis

See the analysis notebooks:

1. [huck-sim](huck-sim/huck_sim.ipynb) - simple hucking odds vs per-throw odds
2. [game-sim](game-sim/game_sim.ipynb) - simple per-possession scoring odds
3. [the-flip](the-flip/the_flip.ipynb) - flipping with a biased frisbee
4. [throw-sim](throw-sim/throw_sim.ipynb) - flipping with a biased frisbee
5. [break-sim](break-sim/break_sim.ipynb) - flipping with a biased frisbee
6. [ufa-stats](ufa-stats/ufa_stats.ipynb) - flipping with a biased frisbee

## Rebuild the book

The book is written in Markdown, typeset with [Typst](https://typst.app) using the [Bookly](https://github.com/maucejo/bookly) book template, and transformed from Markdown to Typst by [Pandoc](https://pandoc.org) plus custom code (see [tools](tools/)).

First, install the dependencies (Python v3.12, Typst, Pandoc, Imagemagick, uv):

```sh
brew install typst pandoc imagemagick uv
```

Then, rebuild all outputs via:

```sh
bash build.sh all
```

## Copyright & License

The book _content_ (the text, the images, the figures, etc) is copyright by me, and strictly All Rights Reserved. © 2026 Justin Shacklette

The book building _code_ ([tools/](tools), [build.sh](build.sh), etc) is **also copyright by me**, but licensed via MIT.

See [LICENSE.md](LICENSE.md)
