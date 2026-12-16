import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

NTFY_URL = "https://ntfy.sh/"


def send_alert(user: str, names: list[str], headline: str, url: str | None) -> None:
    payload = {
        "topic": os.environ[f"NTFY_TOPIC_{user.upper()}"],
        "title": ", ".join(names),
        "message": headline
    }
    if url:
        payload["click"] = url

    response = requests.post(NTFY_URL, json=payload, timeout=10)
    response.raise_for_status()