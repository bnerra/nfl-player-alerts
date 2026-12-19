import sys

from injuries import process_injuries
from matcher import process_news
from models import parse_injuries
from poller import fetch_injuries, fetch_news, save_raw


def run(seeding: bool, save: bool) -> None:
    news = fetch_news()
    injuries = fetch_injuries()
    if save:
        save_raw(news)
        save_raw(injuries, "espn-injuries")

    failures = process_news(news, seeding)
    failures += process_injuries(parse_injuries(injuries), seeding)

    if failures:
        raise RuntimeError(f"{failures} alert(s) failed to send")


def handler(event: dict, context) -> None:
    run(seeding=event.get("seed", False), save=False)


def main() -> None:
    run(seeding="--seed" in sys.argv, save=True)


if __name__ == "__main__":
    main()