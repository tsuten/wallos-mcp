import pytest
from fastmcp.exceptions import ToolError

from wallos_mcp.client import WallosClient, get_client

from tests.support import install_client, json_response


def test_from_env_requires_both(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WALLOS_BASE_URL", raising=False)
    monkeypatch.delenv("WALLOS_API_KEY", raising=False)
    with pytest.raises(ToolError, match="WALLOS_BASE_URL"):
        WallosClient.from_env()


def test_from_env_strips_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WALLOS_BASE_URL", "https://wallos.example.com/")
    monkeypatch.setenv("WALLOS_API_KEY", "secret-key")
    client = WallosClient.from_env()
    assert client.base_url == "https://wallos.example.com"


def test_bool_and_api_key_go_in_the_form_body() -> None:
    seen = install_client(json_response({"success": True, "title": "ok"}))

    get_client().post(
        "api/subscriptions/set_subscriptions.php",
        {"action": "add", "auto_renew": True, "notify": False, "notes": None},
    )

    assert seen["method"] == "POST"
    assert seen["url"] == "https://wallos.example.com/api/subscriptions/set_subscriptions.php"
    assert "api_key" not in seen["url"]
    assert seen["content_type"].startswith("application/x-www-form-urlencoded")
    assert seen["body"]["api_key"] == "secret-key"
    assert seen["body"]["auto_renew"] == "1"
    assert seen["body"]["notify"] == "0"
    assert "notes" not in seen["body"]


def test_success_false_raises_tool_error() -> None:
    install_client(
        json_response(
            {
                "success": False,
                "title": "Invalid date",
                "message": "next_payment must be YYYY-MM-DD",
            }
        )
    )

    with pytest.raises(ToolError, match="Invalid date: next_payment must be YYYY-MM-DD"):
        get_client().post("api/subscriptions/get_subscriptions.php")


def test_success_false_without_message_uses_title() -> None:
    install_client(json_response({"success": False, "title": "Invalid API key"}))

    with pytest.raises(ToolError, match="^Invalid API key$"):
        get_client().post("api/subscriptions/get_subscription.php", {"id": 1})
