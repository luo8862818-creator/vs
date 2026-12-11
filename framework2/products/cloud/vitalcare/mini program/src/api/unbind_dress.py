from __future__ import annotations

from typing import Any

import requests


class UnbindDressApi:
    path = "/sleeping-bag/user/sysUserDevice/unbindDress"

    def __init__(
        self,
        base_url: str,
        timeout: int = 15,
        token_header: str = "X-Access-Token",
        tenant_id: str | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token_header = token_header
        self.tenant_id = tenant_id

    def unbind(self, token: str, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"Content-Type": "application/json", self.token_header: token}
        if self.tenant_id:
            headers["X-Tenant-Id"] = self.tenant_id
        response = requests.post(
            f"{self.base_url}{self.path}",
            json=body,
            headers=headers,
            timeout=self.timeout,
        )
        return response.json()
