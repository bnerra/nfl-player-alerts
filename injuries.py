import json
from pathlib import Path

import requests

from models import Injury
from notifier import send_injury_alert
from store import connect_injuries, get_injury_state, save_injury_state

BASE_DIR = Path(__file__).parent


def process_injuries(injuries: dict[int, Injury], seeding: bool) -> int:
    table = connect_injuries()
    users = json.loads((BASE_DIR / "players.json").read_text(encoding="utf-8"))
    failures = 0

    for user, players in users.items():
        for player in players:
            injury = injuries.get(player["id"])
            if injury is None:
                continue

            status = injury.type.abbreviation
            note_date = injury.date.isoformat()
            state = get_injury_state(table, user, player["id"])
            previous_status = state["status"] if state else None

            if state and previous_status == status and state["note_date"] == note_date:
                continue

            if seeding:
                kind = "SEEDED"
            elif state is None:
                kind = "INJURY"
            elif previous_status != status:
                kind = "STATUS"
            else:
                kind = "NOTE"

            if not seeding:
                try:
                    send_injury_alert(user, injury, previous_status)
                except requests.RequestException as error:
                    code = error.response.status_code if error.response is not None else "no response"
                    print(f"[{user}] | FAILED | {player['name']} | {type(error).__name__} ({code})")
                    failures += 1
                    continue

            save_injury_state(table, user, player["id"], status, note_date)
            print(f"[{user}] | {kind} | {player['name']} | {status}")

    return failures