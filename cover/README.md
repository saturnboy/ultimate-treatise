# Book Cover

The book cover image. As a python script. Using the [drawsvg](https://tangled.org/cduck.me/drawsvg/) library.

## Deps

- [uv](https://docs.astral.sh/uv/)
- Python 3.12 (uv will fetch it)
- [Inter](https://fonts.google.com/specimen/Inter) font

Nothing to install: `cover.py` lists its one dependency in its own header, and `uv run` fetches it.

## Run

```sh
uv run cover.py                       # 7in x 10in (default)
uv run cover.py --pdf                 # 8.5in x 11in
uv run cover.py --bw                  # black & white
uv run cover.py --output <filename>   # outputs to filename (default: cover.svg)
```
