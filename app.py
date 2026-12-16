import sys

from matcher import process_news
from poller import fetch_news, save_raw


def main() -> None:
    news = fetch_news()
    save_raw(news)
    process_news(news, seeding="--seed" in sys.argv)


if __name__ == "__main__":
    main()