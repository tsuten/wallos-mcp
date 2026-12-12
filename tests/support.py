import urllib.parse

import httpx

from wallos_mcp.client import WallosClient, set_client


def install_client(handler) -> dict:
    seen: dict = {}

    def wrapped(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["content_type"] = request.headers.get("content-type", "")
        seen["body"] = dict(urllib.parse.parse_qsl(request.content.decode()))
        return handler(request)

    set_client(
        WallosClient(
            "https://wallos.example.com/",
            "secret-key",
            http=httpx.Client(transport=httpx.MockTransport(wrapped)),
        )
    )
    return seen


def json_response(payload: dict):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    return handler
