import json
from datetime import datetime, timezone
from pathlib import Path

import requests

NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news"
INJURIES_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
ROTOWIRE_URL = "https://www.rotowire.com/rss/news.php?sport=NFL"
BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "data" / "raw"


def fetch_news() -> dict:
    response = requests.get(NEWS_URL, params={"limit": 50}, timeout=10)
    response.raise_for_status()
    return response.json()


def fetch_injuries() -> dict:
    response = requests.get(INJURIES_URL, timeout=15)
    response.raise_for_status()
    return response.json()


def fetch_rotowire() -> str:
    response = requests.get(ROTOWIRE_URL, timeout=10)
    response.raise_for_status()
    return response.text

def save_raw_text(text: str, name: str, extension: str) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = RAW_DIR / f"{name}-{timestamp}.{extension}"

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

    return path


def save_raw(data: dict, name: str = "espn-news") -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%%M-%SZ")
    path = RAW_DIR / f"{name}-{timestamp}.json"

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    return path

def main() -> None:
    news = fetch_news()
    saved_to = save_raw(news)
    print(f"Saved {len(news['articles'])} articles to {saved_to}")


if __name__ == "__main__":
    main()