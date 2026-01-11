import requests
import time
import os

SCOREBOARD_URL = "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
SUMMARY_URL = "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={}"

DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK"]
POLL_INTERVAL = 15  # seconds

previous_bonus = {}


def send_discord_alert(message):
    requests.post(DISCORD_WEBHOOK, json={"content": message}, timeout=5)


def get_live_games():
    data = requests.get(SCOREBOARD_URL, timeout=10).json()
    return [
        event["id"]
        for event in data.get("events", [])
        if event["competitions"][0]["status"]["type"]["state"] == "in"
    ]


def get_bonus_team(game_id):
    summary = requests.get(SUMMARY_URL.format(game_id), timeout=10).json()

    bonus_status = summary["status"]["type"].get("bonusStatus", "NONE")
    if bonus_status == "NONE":
        return None, None

    possession = summary.get("situation", {}).get("possession")
    if not possession:
        return None, None

    for team in summary["boxscore"]["teams"]:
        if team["team"]["id"] != possession:
            return team["team"]["displayName"], bonus_status

    return None, None


while True:
    try:
        for game_id in get_live_games():
            team, bonus_status = get_bonus_team(game_id)

            if team and previous_bonus.get(game_id) != team:
                send_discord_alert(
                    f"🚨 **BONUS ALERT** 🚨\n"
                    f"**{team}** entered the **{bonus_status.replace('_', ' ')}**"
                )
                previous_bonus[game_id] = team

            if not team:
                previous_bonus[game_id] = None

    except Exception as e:
        print("Error:", e)

    time.sleep(POLL_INTERVAL)
