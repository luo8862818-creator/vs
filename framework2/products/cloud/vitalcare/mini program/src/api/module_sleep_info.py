from __future__ import annotations

from typing import Any

import requests


class ModuleSleepInfoApi:
    path = "/sleeping-bag/sys/module/getSleepInfo"

    def __init__(self, base_url: str, timeout: int = 15, token_header: str = "X-Access-Token"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token_header = token_header

    def get(self, token: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        response = requests.post(
            f"{self.base_url}{self.path}",
            json=body or {},
            headers={"Content-Type": "application/json", self.token_header: token},
            timeout=self.timeout,
        )
        return response.json()
