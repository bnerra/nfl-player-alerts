import json
from pathlib import Path

from store import connect_follows

BASE_DIR = Path(__file__).parent


def main() -> None:
    table = connect_follows()
    users = json.loads((BASE_DIR / "players.json").read_text(encoding="utf-8"))

    with table.batch_writer() as batch:
        for user, players in users.items():
            for player in players:
                batch.put_item(
                    Item={
                        "user": user,
                        "athlete_id": player["id"],
                        "name": player["name"],
                    }
                )
                print(f"Added {user} | {player['id']} | {player['name']}")


if __name__ == "__main__":
    main()