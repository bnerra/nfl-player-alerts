import os
from functools import cache
from pathlib import Path

import boto3
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


@cache
def get_webhook_url(user: str) -> str:
    name = f"{os.environ['PARAM_PREFIX']}/discord-webhook-{user}"
    response = boto3.client("ssm").get_parameter(Name=name, WithDecryption=True)
    return response["Parameter"]["Value"]


def send_alert(user: str, names: list[str], headline: str, url: str | None) -> None:
    webhook_url = get_webhook_url(user)

    lines = [f"**{', '.join(names)}**", headline]
    if url:
        lines.append(url)

    payload = {
        "content": "\n".join(lines),
        "allowed_mentions": {"parse": []},
    }

    response = requests.post(webhook_url, json=payload, timeout=10)
    response.raise_for_status()