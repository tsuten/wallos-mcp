"""stdio または Streamable HTTP で動く Wallos MCP サーバ。"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from wallos_mcp.client import get_client

HTTP_PATH = "/mcp"

mcp = FastMCP(
    "Wallos",
    instructions=(
        "Wallos の購読と、カテゴリ・通貨・支払い方法・世帯メンバーを読み書きする。"
        "追加や更新の前に一覧ツールで id を取り、その id を渡す。名前から id は推測しない。"
    ),
)


def load_local_env(path: Path | None = None) -> None:
    """カレントディレクトリの .env を、まだ無い環境変数だけに入れる。"""
    env_file = path if path is not None else Path.cwd() / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        if not key or key in os.environ:
            continue
        os.environ[key] = value.strip().strip('"').strip("'")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="wallos-mcp",
        description="Wallos MCP サーバ。引数なしは stdio、http で Streamable HTTP を待つ。",
    )
    parser.add_argument(
        "transport",
        nargs="?",
        choices=("stdio", "http"),
        default="stdio",
        help="stdio（既定）または http",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="HTTP の待受アドレス。既定は 127.0.0.1（環境変数 WALLOS_HTTP_HOST）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="HTTP の待受ポート。既定は 8000（環境変数 WALLOS_HTTP_PORT）",
    )
    return parser.parse_args(argv)


def http_bind(args: argparse.Namespace) -> tuple[str, int]:
    host = args.host or os.environ.get("WALLOS_HTTP_HOST", "127.0.0.1")
    if args.port is None:
        raw = os.environ.get("WALLOS_HTTP_PORT", "8000")
        try:
            port = int(raw)
        except ValueError:
            raise SystemExit(f"WALLOS_HTTP_PORT は整数にしてください: {raw}") from None
    else:
        port = args.port
    if not 1 <= port <= 65535:
        raise SystemExit(f"ポートは 1 から 65535 にしてください: {port}")
    return host, port


def main(argv: list[str] | None = None) -> None:
    import wallos_mcp.tools  # noqa: F401

    load_local_env()
    args = parse_args(argv)
    try:
        get_client()
    except ToolError as exc:
        raise SystemExit(str(exc)) from exc

    if args.transport == "http":
        host, port = http_bind(args)
        # 中間プロキシが SSE をバッファ境界で切る。JSON の一括応答にして途中切断を避ける。
        mcp.run(
            transport="http",
            host=host,
            port=port,
            path=HTTP_PATH,
            json_response=True,
            stateless_http=True,
        )
        return
    mcp.run(transport="stdio")
