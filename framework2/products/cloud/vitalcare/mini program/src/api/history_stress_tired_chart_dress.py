from __future__ import annotations

from typing import Any

import requests


class HistoryStressTiredChartDressApi:
    path = "/sleeping-bag/history/getStressTiredHistoryChartDress"

    def __init__(self, base_url: str, timeout: int = 15, token_header: str = "X-Access-Token"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token_header = token_header

    def get(self, token: str, query: dict[str, Any]) -> dict[str, Any]:
        response = requests.get(
            f"{self.base_url}{self.path}",
            params=query,
            headers={self.token_header: token},
            timeout=self.timeout,
        )
        return response.json()
