"""購読と参照マスタの MCP ツール。"""

from __future__ import annotations

import html
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import Field

from wallos_mcp.client import get_client
from wallos_mcp.server import mcp

# API は 1=日, 2=週, 3=月, 4=年。5（単発）は拒否されるので出さない。
_CYCLE_CODE = {"days": 1, "weeks": 2, "months": 3, "years": 4}

_SUBSCRIPTION_FIELDS = (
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
)
_TEXT_FIELDS = frozenset(
    {
        "name",
        "notes",
        "url",
        "category_name",
        "payer_user_name",
        "payment_method_name",
    }
)

Sort = Literal[
    "name",
    "id",
    "next_payment",
    "price",
    "payer_user_id",
    "category_id",
    "payment_method_id",
    "inactive",
    "alphanumeric",
]


class Cycle(str, Enum):
    days = "days"
    weeks = "weeks"
    months = "months"
    years = "years"


def _cycle_code(cycle: Cycle | None) -> int | None:
    if cycle is None:
        return None
    return _CYCLE_CODE[cycle.value]


def _project(row: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    projected: dict[str, Any] = {}
    for field in fields:
        if field not in row:
            continue
        value = row[field]
        if field in _TEXT_FIELDS and isinstance(value, str):
            value = html.unescape(value)
        projected[field] = value
    return projected


def _write_result(body: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in body.items():
        if key in {"title", "message"} or key.endswith("Id"):
            result[key] = value
    return result


def _rows(body: dict[str, Any], key: str, fields: tuple[str, ...]) -> list[dict[str, Any]]:
    rows = body.get(key) or []
    return [_project(row, fields) for row in rows]


@mcp.tool
def list_subscriptions(
    member: Annotated[str | None, Field(description="世帯メンバー ID。カンマ区切り")] = None,
    category: Annotated[str | None, Field(description="カテゴリ ID。カンマ区切り")] = None,
    payment: Annotated[str | None, Field(description="支払い方法 ID。カンマ区切り")] = None,
    state: Annotated[Literal[0, 1] | None, Field(description="0 が有効、1 が無効")] = None,
    sort: Annotated[Sort | None, Field(description="並び順。省略時は next_payment")] = None,
) -> dict[str, Any]:
    """購読の一覧を返す。"""
    body = get_client().post(
        "api/subscriptions/get_subscriptions.php",
        {
            "member": member,
            "category": category,
            "payment": payment,
            "state": state,
            "sort": sort,
        },
    )
    return {"subscriptions": _rows(body, "subscriptions", _SUBSCRIPTION_FIELDS)}


@mcp.tool
def get_subscription(
    id: Annotated[int, Field(description="購読 ID")],
) -> dict[str, Any]:
    """購読を 1 件返す。"""
    body = get_client().post(
        "api/subscriptions/get_subscription.php",
        {"id": id},
    )
    subscription = body.get("subscription") or {}
    return {"subscription": _project(subscription, _SUBSCRIPTION_FIELDS)}


@mcp.tool
def add_subscription(
    name: Annotated[str, Field(description="購読名")],
    price: Annotated[float, Field(description="価格")],
    currency_id: Annotated[int, Field(description="通貨 ID。list_currencies が返した id")],
    frequency: Annotated[int, Field(description="周期の回数。毎月なら cycle=months かつ 1")],
    cycle: Annotated[Cycle, Field(description="支払周期。days / weeks / months / years")],
    next_payment: Annotated[str, Field(description="次回支払日。YYYY-MM-DD")],
    start_date: Annotated[str | None, Field(description="開始日。YYYY-MM-DD")] = None,
    auto_renew: Annotated[bool | None, Field(description="自動更新")] = None,
    payment_method_id: Annotated[
        int | None, Field(description="支払い方法 ID。list_payment_methods が返した id")
    ] = None,
    payer_user_id: Annotated[
        int | None, Field(description="支払者の世帯メンバー ID。list_household が返した id")
    ] = None,
    category_id: Annotated[
        int | None, Field(description="カテゴリ ID。list_categories が返した id")
    ] = None,
    notes: Annotated[str | None, Field(description="メモ")] = None,
    url: Annotated[str | None, Field(description="URL")] = None,
    notify: Annotated[bool | None, Field(description="支払通知")] = None,
    notify_days_before: Annotated[int | None, Field(description="何日前に通知するか")] = None,
    inactive: Annotated[bool | None, Field(description="無効にするなら true")] = None,
    cancellation_date: Annotated[str | None, Field(description="解約日。YYYY-MM-DD")] = None,
    replacement_subscription_id: Annotated[
        int | None, Field(description="乗り換え先の購読 ID。無効な購読だけ意味を持つ")
    ] = None,
) -> dict[str, Any]:
    """購読を追加する。通貨・カテゴリ・支払い方法・支払者は一覧ツールの id を渡す。名前から id は引かない。"""
    body = get_client().post(
        "api/subscriptions/set_subscriptions.php",
        {
            "action": "add",
            "name": name,
            "price": price,
            "currency_id": currency_id,
            "frequency": frequency,
            "cycle": _cycle_code(cycle),
            "next_payment": next_payment,
            "start_date": start_date,
            "auto_renew": auto_renew,
            "payment_method_id": payment_method_id,
            "payer_user_id": payer_user_id,
            "category_id": category_id,
            "notes": notes,
            "url": url,
            "notify": notify,
            "notify_days_before": notify_days_before,
            "inactive": inactive,
            "cancellation_date": cancellation_date,
            "replacement_subscription_id": replacement_subscription_id,
        },
    )
    return _write_result(body)


@mcp.tool
def update_subscription(
    id: Annotated[int, Field(description="購読 ID")],
    name: Annotated[str | None, Field(description="購読名")] = None,
    price: Annotated[float | None, Field(description="価格")] = None,
    currency_id: Annotated[int | None, Field(description="通貨 ID。list_currencies が返した id")] = None,
    frequency: Annotated[int | None, Field(description="周期の回数")] = None,
    cycle: Annotated[Cycle | None, Field(description="支払周期。days / weeks / months / years")] = None,
    next_payment: Annotated[str | None, Field(description="次回支払日。YYYY-MM-DD")] = None,
    start_date: Annotated[str | None, Field(description="開始日。YYYY-MM-DD")] = None,
    auto_renew: Annotated[bool | None, Field(description="自動更新")] = None,
    payment_method_id: Annotated[
        int | None, Field(description="支払い方法 ID。list_payment_methods が返した id")
    ] = None,
    payer_user_id: Annotated[
        int | None, Field(description="支払者の世帯メンバー ID。list_household が返した id")
    ] = None,
    category_id: Annotated[
        int | None, Field(description="カテゴリ ID。list_categories が返した id")
    ] = None,
    notes: Annotated[str | None, Field(description="メモ")] = None,
    url: Annotated[str | None, Field(description="URL")] = None,
    notify: Annotated[bool | None, Field(description="支払通知")] = None,
    notify_days_before: Annotated[int | None, Field(description="何日前に通知するか")] = None,
    inactive: Annotated[bool | None, Field(description="無効にするなら true")] = None,
    cancellation_date: Annotated[str | None, Field(description="解約日。YYYY-MM-DD")] = None,
    replacement_subscription_id: Annotated[
        int | None, Field(description="乗り換え先の購読 ID")
    ] = None,
) -> dict[str, Any]:
    """購読を更新する。省略した項目は変えない。外部キーは一覧ツールの id を渡す。"""
    body = get_client().post(
        "api/subscriptions/set_subscriptions.php",
        {
            "action": "edit",
            "id": id,
            "name": name,
            "price": price,
            "currency_id": currency_id,
            "frequency": frequency,
            "cycle": _cycle_code(cycle),
            "next_payment": next_payment,
            "start_date": start_date,
            "auto_renew": auto_renew,
            "payment_method_id": payment_method_id,
            "payer_user_id": payer_user_id,
            "category_id": category_id,
            "notes": notes,
            "url": url,
            "notify": notify,
            "notify_days_before": notify_days_before,
            "inactive": inactive,
            "cancellation_date": cancellation_date,
            "replacement_subscription_id": replacement_subscription_id,
        },
    )
    return _write_result(body)


@mcp.tool
def delete_subscription(
    id: Annotated[int, Field(description="購読 ID")],
) -> dict[str, Any]:
    """購読を削除する。"""
    body = get_client().post(
        "api/subscriptions/set_subscriptions.php",
        {"action": "delete", "id": id},
    )
    return _write_result(body)


@mcp.tool
def list_categories() -> dict[str, Any]:
    """カテゴリ一覧。購読の category_id には、ここにある id を渡す。"""
    body = get_client().post("api/categories/get_categories.php")
    return {"categories": _rows(body, "categories", ("id", "name"))}


@mcp.tool
def add_category(
    name: Annotated[str, Field(description="カテゴリ名")],
) -> dict[str, Any]:
    """カテゴリを追加する。"""
    body = get_client().post(
        "api/categories/set_categories.php",
        {"action": "add", "name": name},
    )
    return _write_result(body)


@mcp.tool
def update_category(
    id: Annotated[int, Field(description="カテゴリ ID")],
    name: Annotated[str, Field(description="カテゴリ名")],
) -> dict[str, Any]:
    """カテゴリの名前を更新する。"""
    body = get_client().post(
        "api/categories/set_categories.php",
        {"action": "edit", "id": id, "name": name},
    )
    return _write_result(body)


@mcp.tool
def list_currencies() -> dict[str, Any]:
    """通貨一覧とメイン通貨。購読の currency_id には、ここにある id を渡す。"""
    body = get_client().post("api/currencies/get_currencies.php")
    return {
        "main_currency": body.get("main_currency"),
        "currencies": _rows(body, "currencies", ("id", "name", "symbol", "code")),
    }


@mcp.tool
def add_currency(
    name: Annotated[str, Field(description="通貨名")],
    symbol: Annotated[str, Field(description="記号。例: ¥")],
    code: Annotated[str, Field(description="通貨コード。例: JPY")],
    rate: Annotated[float | None, Field(description="為替レート。省略時は 1")] = None,
) -> dict[str, Any]:
    """通貨を追加する。"""
    body = get_client().post(
        "api/currencies/set_currencies.php",
        {"action": "add", "name": name, "symbol": symbol, "code": code, "rate": rate},
    )
    return _write_result(body)


@mcp.tool
def update_currency(
    id: Annotated[int, Field(description="通貨 ID")],
    name: Annotated[str, Field(description="通貨名")],
    symbol: Annotated[str, Field(description="記号")],
    code: Annotated[str, Field(description="通貨コード")],
    rate: Annotated[float | None, Field(description="為替レート")] = None,
) -> dict[str, Any]:
    """通貨を更新する。rate を省略すると変えない。"""
    body = get_client().post(
        "api/currencies/set_currencies.php",
        {"action": "edit", "id": id, "name": name, "symbol": symbol, "code": code, "rate": rate},
    )
    return _write_result(body)


@mcp.tool
def list_payment_methods() -> dict[str, Any]:
    """支払い方法一覧。購読の payment_method_id には、ここにある id を渡す。"""
    body = get_client().post("api/payment_methods/get_payment_methods.php")
    return {"payment_methods": _rows(body, "payment_methods", ("id", "name"))}


@mcp.tool
def add_payment_method(
    name: Annotated[str, Field(description="支払い方法名")],
    enabled: Annotated[bool | None, Field(description="有効にするなら true")] = None,
) -> dict[str, Any]:
    """支払い方法を追加する。"""
    body = get_client().post(
        "api/payment_methods/set_payment_methods.php",
        {"action": "add", "name": name, "enabled": enabled},
    )
    return _write_result(body)


@mcp.tool
def update_payment_method(
    id: Annotated[int, Field(description="支払い方法 ID")],
    name: Annotated[str | None, Field(description="支払い方法名")] = None,
    enabled: Annotated[bool | None, Field(description="有効にするなら true")] = None,
) -> dict[str, Any]:
    """支払い方法を更新する。省略した項目は変えない。"""
    body = get_client().post(
        "api/payment_methods/set_payment_methods.php",
        {"action": "edit", "id": id, "name": name, "enabled": enabled},
    )
    return _write_result(body)


@mcp.tool
def list_household() -> dict[str, Any]:
    """世帯メンバー一覧。購読の payer_user_id には、ここにある id を渡す。"""
    body = get_client().post("api/household/get_household.php")
    return {"household": _rows(body, "household", ("id", "name"))}


@mcp.tool
def add_household_member(
    name: Annotated[str, Field(description="メンバー名")],
    email: Annotated[str | None, Field(description="メールアドレス")] = None,
) -> dict[str, Any]:
    """世帯メンバーを追加する。"""
    body = get_client().post(
        "api/household/set_household.php",
        {"action": "add", "name": name, "email": email},
    )
    return _write_result(body)


@mcp.tool
def update_household_member(
    id: Annotated[int, Field(description="メンバー ID")],
    name: Annotated[str, Field(description="メンバー名")],
    email: Annotated[str | None, Field(description="メールアドレス")] = None,
) -> dict[str, Any]:
    """世帯メンバーを更新する。email を省略すると変えない。"""
    body = get_client().post(
        "api/household/set_household.php",
        {"action": "edit", "id": id, "name": name, "email": email},
    )
    return _write_result(body)
