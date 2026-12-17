from pathlib import Path

import requests

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams"
OUTPUT = Path(__file__).parent / "data" / "all_players.txt"


def get_json(url: str) -> dict:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def main() -> None:
    teams = get_json(BASE_URL)["sports"][0]["leagues"][0]["teams"]
    players = []

    for entry in teams:
        team = entry["team"]
        roster = get_json(f"{BASE_URL}/{team['id']}/roster")

        for group in roster["athletes"]:
            for player in group["items"]:
                position = player["position"]["abbreviation"]
                line = (
                    f'{{ "id": {player["id"]}, "name": "{player["displayName"]}" }},'
                    f"  {position} {team['abbreviation']}"
                )
                players.append((player["displayName"], line))

    players.sort()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(line for _, line in players), encoding="utf-8")
    print(f"Saved {len(players)} players to {OUTPUT}")


if __name__ == "__main__":
    main()