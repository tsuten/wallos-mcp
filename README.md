# Wallos MCP

自前の Wallos（v5.0 以降）を、FastMCP のツールとして読み書きする。購読の一覧・追加・更新・削除と、そのときに必要なカテゴリ・通貨・支払い方法・世帯メンバーだけを扱う。

API キーはツールの引数にしない。環境変数で渡す。

```
WALLOS_BASE_URL=https://wallos.example.com
WALLOS_API_KEY=プロフィール画面の API Key
```

## 起動

引数なしは stdio。同じプロセスを HTTP で待つには `http` を付ける。エンドポイントは `http://127.0.0.1:8000/mcp`。待受は既定でこのマシンだけ。カレントディレクトリの `.env` は、まだ設定されていない変数だけ読む。

```
uv run wallos-mcp
uv run wallos-mcp http
uv run wallos-mcp http --host 127.0.0.1 --port 8000
```

stdio で Cursor に繋ぐ場合:

```json
{
  "mcpServers": {
    "wallos": {
      "command": "uv",
      "args": ["--directory", "d:\\development\\wallos-mcp", "run", "wallos-mcp"],
      "env": {
        "WALLOS_BASE_URL": "https://wallos.example.com",
        "WALLOS_API_KEY": "your-api-key"
      }
    }
  }
}
```

HTTP で繋ぐ場合は、先にサーバを起動してから URL を渡す。API キーはサーバ側の環境変数に置き、クライアントには渡さない。

```json
{
  "mcpServers": {
    "wallos": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

追加や更新の前に、一覧ツールが返した id を渡す。
