"""Write completed UFA game stats to data/ufa-<year>.json, one file per season."""

import json
import sys
from datetime import date
from pathlib import Path

import requests

BASE = "https://www.backend.ufastats.com/web-v1"
DATA_DIR = Path(__file__).parent / "data"
FIRST_SEASON = 2021

# Row fields that identify the row instead of measuring play.
SKIP = {"gameID", "teamID", "teamName", "scoreHome", "scoreAway"}


def fetch(path, key, page_size, **params):
    """Fetch every page of an endpoint (page sizes are capped server-side)."""
    rows, page = [], 1
    while True:
        response = requests.get(
            f"{BASE}/{path}",
            params={**params, "limit": page_size, "page": page},
            timeout=30,
        )
        response.raise_for_status()
        batch = response.json().get(key) or []
        rows += batch
        if len(batch) < page_size:
            return rows
        page += 1


def season(year):
    """Completed games for one season, oldest first."""
    stats = fetch("team-game-stats", "stats", 30, year=year)
    by_game = {}
    for row in stats:
        by_game.setdefault(row["gameID"], {})[row["teamID"]] = row

    games = []
    for meta in fetch("games", "games", 20, years=year):
        rows = by_game.get(meta["gameID"], {})
        home, away = rows.get(meta["homeTeamID"]), rows.get(meta["awayTeamID"])
        # Skip anything unfinished: its stats are a partial box score.
        if meta["status"] != "Final" or not home or not away:
            continue
        games.append(
            {
                "gameID": meta["gameID"],
                "date": meta["startTimestamp"][:10],
                "home": team(meta, home, "home"),
                "away": team(meta, away, "away"),
            }
        )
    games.sort(key=lambda g: g["gameID"])
    return games


def team(meta, row, side):
    """One team's ID, name, score, and stats."""
    return {
        "teamID": meta[side + "TeamID"],
        "team": f"{meta[side + 'TeamCity']} {meta[side + 'TeamName']}",
        "score": meta[side + "Score"],
        **{k: v for k, v in row.items() if k not in SKIP},
    }


def main(years):
    DATA_DIR.mkdir(exist_ok=True)
    for year in years:
        games = season(year)
        if not games:
            print(f"{year}: no games")
            continue
        path = DATA_DIR / f"ufa-{year}.json"
        path.write_text(json.dumps(games, indent=1) + "\n")
        print(f"{year}: {len(games)} games -> {path}")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:]]
    main(args or range(FIRST_SEASON, date.today().year + 1))
