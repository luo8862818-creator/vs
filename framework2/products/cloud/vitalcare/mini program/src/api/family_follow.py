from __future__ import annotations

from typing import Any

import requests


class FamilyFollowApi:
    path = "/sleeping-bag/sys/family/follow"

    def __init__(self, base_url: str, timeout: int = 15, token_header: str = "X-Access-Token"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token_header = token_header

    def follow(self, token: str, body: dict[str, Any] | None = None, raw_body: str | None = None) -> dict[str, Any]:
        headers = {"Content-Type": "application/json", self.token_header: token}
        if raw_body is not None:
            response = requests.post(f"{self.base_url}{self.path}", data=raw_body, headers=headers, timeout=self.timeout)
        else:
            response = requests.post(f"{self.base_url}{self.path}", json=body or {}, headers=headers, timeout=self.timeout)
        return response.json()
