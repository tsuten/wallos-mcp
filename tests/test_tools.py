from wallos_mcp.tools import (
    add_subscription,
    list_categories,
    list_currencies,
    list_subscriptions,
    update_subscription,
)
from wallos_mcp.tools import Cycle

from tests.support import install_client, json_response

_SUBSCRIPTION = {
    "id": 1,
    "name": "AT&amp;T",
    "logo": "logo.png",
    "logo_text_color": "dark",
    "logo_variant": "variant.png",
    "price": 10.5,
    "currency_id": 2,
    "cycle": 3,
    "frequency": 6,
    "next_payment": "2026-01-01",
    "inactive": 0,
    "category_id": 3,
    "category_name": "Music &amp; Audio",
    "payment_method_id": 4,
    "payment_method_name": "PayPal",
    "payer_user_id": 5,
    "payer_user_name": "Jane &amp; John",
    "notes": "a &amp; b",
    "url": "https://example.com/?a=1&amp;b=2",
    "user_id": 9,
    "auto_renew": 1,
    "start_date": "2024-01-01",
    "notify": 1,
}


def test_list_subscriptions_drops_logo_and_unescapes_names() -> None:
    install_client(
        json_response({"success": True, "title": "subscriptions", "subscriptions": [_SUBSCRIPTION]})
    )

    listed = list_subscriptions(state=0, payment="4", category="3", member="5", sort="name")

    item = listed["subscriptions"][0]
    assert set(item) == {
        "id",
        "name",
        "price",
        "currency_id",
        "cycle",
        "frequency",
        "next_payment",
        "inactive",
        "category_id",
        "category_name",
        "payment_method_id",
        "payment_method_name",
        "payer_user_id",
        "payer_user_name",
        "notes",
        "url",
    }
    assert "logo" not in item
    assert "user_id" not in item
    assert "logo_text_color" not in item
    assert item["name"] == "AT&T"
    assert item["category_name"] == "Music & Audio"
    assert item["notes"] == "a & b"
    assert item["url"] == "https://example.com/?a=1&b=2"
    assert item["payer_user_name"] == "Jane & John"


def test_list_subscriptions_sends_filters_as_form() -> None:
    seen = install_client(json_response({"success": True, "subscriptions": []}))

    list_subscriptions(state=0, payment="4", category="3", member="5", sort="name")

    assert seen["body"]["state"] == "0"
    assert seen["body"]["payment"] == "4"
    assert seen["body"]["category"] == "3"
    assert seen["body"]["member"] == "5"
    assert seen["body"]["sort"] == "name"
    assert "payment_method" not in seen["body"]
    assert "api_key" not in seen["url"]


def test_add_subscription_sends_form_and_omits_empty_fields() -> None:
    seen = install_client(
        json_response(
            {
                "success": True,
                "title": "Subscription added",
                "subscriptionId": 55,
                "message": "Subscription added successfully.",
            }
        )
    )

    result = add_subscription(
        name="Netflix",
        price=15.99,
        currency_id=1,
        frequency=1,
        cycle=Cycle.months,
        next_payment="2026-01-01",
        auto_renew=True,
        notify=False,
    )

    assert seen["url"] == "https://wallos.example.com/api/subscriptions/set_subscriptions.php"
    assert seen["content_type"].startswith("application/x-www-form-urlencoded")
    assert seen["body"]["action"] == "add"
    assert seen["body"]["cycle"] == "3"
    assert seen["body"]["auto_renew"] == "1"
    assert seen["body"]["notify"] == "0"
    assert seen["body"]["api_key"] == "secret-key"
    assert "notes" not in seen["body"]
    assert "category_id" not in seen["body"]
    assert "id" not in seen["body"]
    assert result == {
        "title": "Subscription added",
        "subscriptionId": 55,
        "message": "Subscription added successfully.",
    }


def test_update_subscription_omits_unspecified_fields() -> None:
    seen = install_client(
        json_response({"success": True, "title": "Subscription updated", "message": "ok"})
    )

    update_subscription(id=55, price=20, inactive=False)

    assert seen["body"]["action"] == "edit"
    assert seen["body"]["id"] == "55"
    assert seen["body"]["price"] == "20"
    assert seen["body"]["inactive"] == "0"
    assert "name" not in seen["body"]
    assert "cycle" not in seen["body"]
    assert "notes" not in seen["body"]
    assert "auto_renew" not in seen["body"]


def test_list_categories_keeps_id_and_name() -> None:
    install_client(
        json_response(
            {
                "success": True,
                "categories": [
                    {"id": 1, "name": "General &amp; Misc", "order": 1, "in_use": True}
                ],
            }
        )
    )

    listed = list_categories()

    assert listed == {"categories": [{"id": 1, "name": "General & Misc"}]}


def test_list_currencies_keeps_code_symbol_and_main() -> None:
    install_client(
        json_response(
            {
                "success": True,
                "main_currency": 2,
                "currencies": [
                    {
                        "id": 2,
                        "name": "Japanese Yen",
                        "symbol": "¥",
                        "code": "JPY",
                        "rate": "150.0000",
                        "in_use": True,
                    }
                ],
            }
        )
    )

    listed = list_currencies()

    assert listed == {
        "main_currency": 2,
        "currencies": [{"id": 2, "name": "Japanese Yen", "symbol": "¥", "code": "JPY"}],
    }
