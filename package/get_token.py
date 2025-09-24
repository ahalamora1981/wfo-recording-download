import json
import tomllib
import requests
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

with open(BASE_DIR / "config.toml", "rb") as f:
    config_data = tomllib.load(f)
    server_config = config_data["server"]

def get_token(
    hostname: str = server_config["hostname"],
    username: str = server_config["username"],
    password: str = server_config["password"],
) -> str:
    url = f"https://{hostname}/wfo/rest/core-api/auth/token"

    payload = json.dumps({"user": username, "password": password})

    headers = {
        "Content-Type": "application/json",
    }

    response = requests.request("POST", url, headers=headers, data=payload)

    if response.ok:
        token = response.json()["AuthToken"]["token"]
        return token
    else:
        raise Exception(
            f"Failed to get token. Status Code: {response.status_code}, Response Text: {response.text}"
        )
