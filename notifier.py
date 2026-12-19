import os
from datetime import datetime
from functools import cache
from pathlib import Path
from zoneinfo import ZoneInfo

import boto3
import requests
from dotenv import load_dotenv

from models import Injury

load_dotenv(Path(__file__).parent / ".env")
CENTRAL = ZoneInfo("America/Chicago")


@cache
def get_webhook_url(user: str) -> str:
    name = f"{os.environ['PARAM_PREFIX']}/discord-webhook-{user}"
    response = boto3.client("ssm").get_parameter(Name=name, WithDecryption=True)
    return response["Parameter"]["Value"]


def send_message(user: str, lines: list[str]) -> None:
    payload = {
        "content": "\n".join(lines),
        "allowed_mentions": {"parse": []},
    }
    response = requests.post(get_webhook_url(user), json=payload, timeout=10)
    response.raise_for_status()



def send_alert(user: str, names: list[str], headline: str, url: str | None, published: datetime) -> None:
    webhook_url = get_webhook_url(user)

    lines = [f"📰 **{', '.join(names)}**", headline]
    if url:
        lines.append(url)
        lines.append(f"ESPN, published {published.astimezone(CENTRAL):%a %I:%M %p} CT")
    send_message(user, lines)

    payload = {
        "content": "\n".join(lines),
        "allowed_mentions": {"parse": []},
    }

    response = requests.post(webhook_url, json=payload, timeout=10)
    response.raise_for_status()


def send_injury_alert(user: str, injury: Injury, previous_status: str | None) -> None:
    status = injury.type.abbreviation
    change = f"{previous_status} → {status}" if previous_status and previous_status != status else status

    lines = [f"🏥 **{injury.athlete.displayName}**: {change}"]
    if injury.details and injury.details.type:
        detail = injury.details.type
        if injury.details.returnDate:
            detail += f", expected back {injury.details.returnDate}"
        lines.append(detail)
    if injury.shortComment:
        lines.append(injury.shortComment)
    lines.append(f"ESPN, updated {injury.date.astimezone(CENTRAL):%a %I:%M %p} CT")

    send_message(user, lines)