from __future__ import annotations

from typing import Any

import requests


class AppLoginApi:
    path = "/sleeping-bag/sys/login"

    def __init__(self, base_url: str, timeout: int = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def login(self, body: dict[str, Any]) -> dict[str, Any]:
        response = requests.post(
            f"{self.base_url}{self.path}",
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        return response.json()

    @staticmethod
    def extract_token(response_json: dict[str, Any]) -> str:
        token = (response_json.get("result") or {}).get("token")
        if not token:
            raise AssertionError("App 登录响应中未提取到 $.result.token")
        return token
