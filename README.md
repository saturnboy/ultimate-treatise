# Ultimate Treatise

A mathy exploration of ultimate frisbee strategy. Should you huck more or less? Why are some defensive breaks more valuable than others? Does the flip even matter? How do I improve as a player?

## The Book

Download the latest version:

- **PDF** - [color](https://github.com/saturnboy/ultimate-treatise/releases/download/v0.7/ultimate-treatise-v0.7.pdf) and [black & white](https://github.com/saturnboy/ultimate-treatise/releases/download/v0.7/ultimate-treatise-bw-v0.7.pdf)
- **EPUB** - [color](https://github.com/saturnboy/ultimate-treatise/releases/download/v0.7/ultimate-treatise-v0.7.epub) and [black & white](https://github.com/saturnboy/ultimate-treatise/releases/download/v0.7/ultimate-treatise-bw-v0.7.epub)

Or see [All Releases](https://github.com/saturnboy/ultimate-treatise/releases)

## Contents

Read the _minimally formatted_ markdown content:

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

1. [huck-sim](huck-sim/huck_sim.ipynb) - hucking odds vs per-throw odds
2. [game-sim](game-sim/game_sim.ipynb) - per-possession scoring odds
3. [the-flip](the-flip/the_flip.ipynb) - odds when flipping a biased frisbee
4. [throw-sim](throw-sim/throw_sim.ipynb) - throws and turnovers
5. [break-sim](break-sim/break_sim.ipynb) - value of a defensive break
6. [ufa-stats](ufa-stats/ufa_stats.ipynb) - UFA stats: hucks, throwing efficiency, etc

## Build

The book is written in Markdown, typeset with [Typst](https://typst.app) using the [Bookly](https://github.com/maucejo/bookly) book template, and transformed from Markdown to Typst by [Pandoc](https://pandoc.org) plus custom code (see [tools](tools/)).

To build the book, install the dependencies (Python v3.12, Typst, Pandoc, Imagemagick, uv):

```sh
brew install typst pandoc imagemagick uv
```

Then, build all outputs:

```sh
bash build.sh all
```

## Copyright & License

The book _content_ (the text, the images, the figures, etc) is copyright by me, and strictly All Rights Reserved. © 2026 Justin Shacklette

The book building _code_ ([tools/](tools), [build.sh](build.sh), etc) is **also copyright by me**, but licensed via MIT.

See [LICENSE.md](LICENSE.md)
