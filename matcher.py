import json
from pathlib import Path

from models import parse_articles

RAW_DIR = Path("data/raw")
MAX_TAGGED_PLAYERS = 5


def main() -> None:
    newest_file = max(RAW_DIR.glob("espn-news-*.json"))
    articles = parse_articles(newest_file.read_text(encoding="utf-8"))
    users = json.loads(Path("players.json").read_text(encoding="utf-8"))

    for user, players in users.items():
        for article in articles:
            names = [p["name"] for p in players if p["id"] in article.athlete_ids]
            if names:
                kind = "ROUNDUP" if len(article.athlete_ids) > MAX_TAGGED_PLAYERS else "ALERT"
                print(f"[{user}] | {kind} | {', '.join(names)} | {article.headline}")


if __name__ == "__main__":
    main()