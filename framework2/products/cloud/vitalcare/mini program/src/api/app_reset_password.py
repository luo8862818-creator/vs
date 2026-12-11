from __future__ import annotations

from typing import Any

import requests


class AppResetPasswordApi:
    path = "/sleeping-bag/sys/user/resetPwdByPhone"

    def __init__(self, base_url: str, timeout: int = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def reset(self, body: dict[str, Any]) -> dict[str, Any]:
        response = requests.put(
            f"{self.base_url}{self.path}",
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        return response.json()
