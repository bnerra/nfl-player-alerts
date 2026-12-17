import json
import sys
from pathlib import Path

import requests

from models import parse_articles
from notifier import send_alert
from store import connect, get_sent_version, mark_sent

BASE_DIR = Path(__file__).parent
RAW_DIR = Path("data/raw")
MAX_TAGGED_PLAYERS = 5


def process_news(news: dict, seeding: bool) -> None:
    db = connect()
    articles = parse_articles(news)
    users = json.loads((BASE_DIR / "players.json").read_text(encoding="utf-8"))
    failures = 0

    for user, players in users.items():
        for article in articles:
            names = [p["name"] for p in players if p["id"] in article.athlete_ids]
            if not names:
                continue

            if len(article.athlete_ids) > MAX_TAGGED_PLAYERS:
                kind = "ROUNDUP"
            else:
                published = article.published.isoformat()
                sent_version = get_sent_version(db, user, article.id)

                if sent_version == published:
                    continue

                if seeding:
                    kind = "SEEDED"
                elif sent_version is None:
                    kind = "ALERT"
                    try:
                        send_alert(user, names, article.headline, article.url)
                    except requests.RequestException as error:
                        status = error.response.status_code if error.response is not None else "no response"
                        print(f"[{user}] | FAILED | {article.headline} | {type(error).__name__} ({status})")
                        failures += 1
                        continue
                else:
                    kind = "UPDATED"

                mark_sent(db, user, article.id, published)

            print(f"[{user}] | {kind} | {', '.join(names)} | {article.headline}")

    if failures:
        raise RuntimeError(f"{failures} alert(s) failed to send")


def main() -> None:
    newest_file = max(RAW_DIR.glob("espn-news-*.json"))
    news = json.loads(newest_file.read_text(encoding="utf-8"))
    process_news(news, seeding="--seed" in sys.argv)
            


if __name__ == "__main__":
    main()