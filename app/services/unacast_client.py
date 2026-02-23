from datetime import datetime

import requests

from app.config import settings
from app.schemas import LocationPoint


class UnacastClient:
    def __init__(self) -> None:
        self.base_url = settings.unacast_base_url.rstrip("/")
        self.api_key = settings.unacast_api_key
        self.path = settings.unacast_locations_path

    def fetch_locations(self) -> list[LocationPoint]:
        if not self.api_key:
            return []

        url = f"{self.base_url}{self.path}"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()

        payload = response.json()
        items = payload.get("data", payload if isinstance(payload, list) else [])

        points: list[LocationPoint] = []
        for item in items:
            points.append(
                LocationPoint(
                    user_id=str(item.get("user_id", "")),
                    latitude=float(item.get("latitude")),
                    longitude=float(item.get("longitude")),
                    phone_number=str(item.get("phone_number", "")),
                    timestamp=_parse_timestamp(item.get("timestamp")),
                )
            )
        return points


def _parse_timestamp(raw_value):
    if not raw_value:
        return None
    if isinstance(raw_value, datetime):
        return raw_value
    try:
        return datetime.fromisoformat(str(raw_value).replace("Z", "+00:00"))
    except ValueError:
        return None
