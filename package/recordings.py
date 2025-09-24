import json
import tomllib
import requests
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

with open(BASE_DIR / "config.toml", "rb") as f:
    config_data = tomllib.load(f)
    server_config = config_data["server"]


def search_recordings(
    token: str,
    hostname: str = server_config["hostname"],
    beginPeriod: str = "2025-09-20T10:00:00.000Z",
    endPeriod: str = "2025-09-20T10:15:00.000Z",
) -> dict:
    url = f"https://{hostname}/DASWebAPI/Query/ExecuteDynamicQuery"

    payload = json.dumps(
        {
            "userID": 0,
            "period": {
                "beginPeriod": beginPeriod,
                "endPeriod": endPeriod,
                "timeOfDateBegin": "00:00:00",
                "timeOfDateEnd": "23:59:59",
                "type": "Absolute",
            },
        }
    )

    headers = {
        "Content-Type": "application/json",
        "Impact360AuthToken": token,
    }

    response = requests.request(
        "POST", url, headers=headers, data=payload, timeout=server_config["timeout"]
    )

    if response.ok:
        return response.json()
    else:
        raise Exception(
            f"Failed to search recordings. Status Code: {response.status_code}, Response Text: {response.text}"
        )


def download_recording_file(
    token: str,
    transaction_id: str,
    hostname: str = server_config["hostname"],
) -> bytes:
    url = f"https://{hostname}/api/recording/locator/v1/export/interactions/{transaction_id}"

    payload = json.dumps(
        {
            "types": ["Audio"],
            "encrypted": False,
            "audio_format": "AAC",
            "container_format": "mp4",
        }
    )

    headers = {"Content-Type": "application/json", "Impact360AuthToken": token}

    response = requests.request(
        "POST", url, headers=headers, data=payload, timeout=server_config["timeout"]
    )

    if response.ok:
        return response.content
    else:
        raise Exception(
            f"Failed to get recording file. Status Code: {response.status_code}, Response Text: {response.text}"
        )
