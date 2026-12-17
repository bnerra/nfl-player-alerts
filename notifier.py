import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


def send_alert(user: str, names: list[str], headline: str, url: str | None) -> None:
    webhook_url = os.environ[f"DISCORD_WEBHOOK_{user.upper()}"]

    lines = [f"**{', '.join(names)}**", headline]
    if url:
        lines.append(url)

    payload = {
        "content": "\n".join(lines),
        "allowed_mentions": {"parse": []},
    }

    response = requests.post(webhook_url, json=payload, timeout=10)
    response.raise_for_status()