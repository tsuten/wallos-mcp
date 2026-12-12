"""Wallos HTTP API への薄いクライアント。"""

from __future__ import annotations

import os
from typing import Any

import httpx
from fastmcp.exceptions import ToolError

DEFAULT_TIMEOUT_SECONDS = 15.0


class WallosClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        http: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._http = http if http is not None else httpx.Client(timeout=timeout)

    @classmethod
    def from_env(cls) -> WallosClient:
        base_url = os.environ.get("WALLOS_BASE_URL", "").strip()
        api_key = os.environ.get("WALLOS_API_KEY", "").strip()
        if not base_url or not api_key:
            raise ToolError("WALLOS_BASE_URL と WALLOS_API_KEY を設定してください。")
        return cls(base_url, api_key)

    def post(self, path: str, fields: dict[str, Any] | None = None) -> dict[str, Any]:
        # 書き込みは $_POST だけを読む。JSON ボディは空になる。
        # 真偽値は "1" / "0"。JSON の true は意図した値にならない。
        data: dict[str, str] = {"api_key": self.api_key}
        for key, value in (fields or {}).items():
            if value is None:
                continue
            if isinstance(value, bool):
                data[key] = "1" if value else "0"
            else:
                data[key] = str(value)

        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            response = self._http.post(url, data=data)
        except httpx.HTTPError as exc:
            raise ToolError(f"Wallos に接続できません: {exc}") from exc

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ToolError(f"Wallos が HTTP {exc.response.status_code} を返しました。") from exc

        try:
            body = response.json()
        except ValueError as exc:
            raise ToolError("Wallos の応答が JSON ではありません。") from exc

        if not isinstance(body, dict):
            raise ToolError("Wallos の応答がオブジェクトではありません。")

        if not body.get("success"):
            title = str(body.get("title") or "Wallos API error")
            message = body.get("message") or ""
            if message:
                raise ToolError(f"{title}: {message}")
            raise ToolError(title)

        return body


_client: WallosClient | None = None


def get_client() -> WallosClient:
    global _client
    if _client is None:
        _client = WallosClient.from_env()
    return _client


def set_client(client: WallosClient | None) -> None:
    global _client
    _client = client
