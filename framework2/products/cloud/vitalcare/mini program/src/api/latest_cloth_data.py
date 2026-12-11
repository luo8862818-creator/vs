from __future__ import annotations

from typing import Any

import requests


class LatestClothDataApi:
    path = "/sleeping-bag/sys/wx/getLatestClothData"

    def __init__(self, base_url: str, timeout: int = 15, token_header: str = "X-Access-Token"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token_header = token_header

    def get_latest(self, token: str, query: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Content-Type": "application/json",
            self.token_header: token,
        }
        response = requests.post(
            f"{self.base_url}{self.path}",
            params=query,
            json=body,
            headers=headers,
            timeout=self.timeout,
        )
        return response.json()
