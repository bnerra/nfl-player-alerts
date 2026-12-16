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