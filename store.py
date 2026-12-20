import os
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")



def connect():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def get_sent_version(table, user: str, article_id: int) -> str | None:
    response = table.get_item(Key={"user": user, "article_id": article_id})
    item = response.get("Item")
    return item["published"] if item else None


def mark_sent(table, user: str, article_id: int, published: str) -> None:
    table.put_item(
        Item={"user": user, "article_id": article_id, "published": published}
    )


def connect_injuries():
    return boto3.resource("dynamodb").Table(os.environ["INJURY_TABLE_NAME"])


def get_injury_state(table, user: str, athlete_id: int) -> dict | None:
    response = table.get_item(Key={"user": user, "athlete_id": athlete_id})
    return response.get("Item")


def save_injury_state(table, user: str, athlete_id: int, status: str, note_date: str | None) -> None:
    table.put_item(
        Item={
            "user": user,
            "athlete_id": athlete_id,
            "status": status,
            "note_date": note_date,
        }
    )


def connect_follows():
    return boto3.resource("dynamodb").Table(os.environ["FOLLOWS_TABLE_NAME"])



def load_players() -> dict[str, list[dict]]:
    table = connect_follows()
    users: dict[str, list[dict]] = {}
    scan_args = {}

    while True:
        response = table.scan(**scan_args)
        for item in response["Items"]:
            users.setdefault(item["user"], []).append(
                {"id": int(item["athlete_id"]), "name": item.get("name", "Unknown")}
            )
        if "LastEvaluatedKey" not in response:
            break
        scan_args["ExclusiveStartKey"] = response["LastEvaluatedKey"]

    if not users:
        raise RuntimeError("No followed players found. Is the follows table empty?")

    return users