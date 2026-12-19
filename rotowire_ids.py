import json
import re
from pathlib import Path

import requests

BASE_DIR = Path(__file__).parent
CACHE = BASE_DIR / "data" / "sleeper_players.json"
SLEEPER_URL = "https://api.sleeper.app/v1/players/nfl"
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def normalize(name: str) -> str:
    words = re.sub(r"[^a-z ]", "", name.lower()).split()
    return "".join(w for w in words if w not in SUFFIXES)


def load_sleeper() -> dict:
    if not CACHE.exists():
        print("Downloading Sleeper players (about 5 MB, once)...")
        response = requests.get(SLEEPER_URL, timeout=60)
        response.raise_for_status()
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(response.text, encoding="utf-8")
    return json.loads(CACHE.read_text(encoding="utf-8"))


def main() -> None:
    sleeper = load_sleeper()
    users = json.loads((BASE_DIR / "players.json").read_text(encoding="utf-8"))

    by_name = {}
    for player in sleeper.values():
        if player.get("team") and player.get("rotowire_id"):
            full = f"{player.get('first_name', '')} {player.get('last_name', '')}"
            by_name.setdefault(normalize(full), []).append(player)

    for user, players in users.items():
        print(f"\n[{user}]")
        for p in players:
            matches = by_name.get(normalize(p["name"]), [])
            if not matches:
                print(f"  NOT FOUND: {p['name']}")
            for m in matches:
                print(f"  {p['name']}: rotowire_id {m['rotowire_id']} ({m.get('position')} {m.get('team')})")


if __name__ == "__main__":
    main()