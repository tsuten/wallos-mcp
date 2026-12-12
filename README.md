# Wallos MCP

Read and write a self-hosted Wallos instance (v5.0 or newer) through FastMCP tools. It covers listing, adding, updating, and deleting subscriptions, plus the categories, currencies, payment methods, and household members those operations need.

The API key is not a tool argument. Pass it through environment variables.

```
WALLOS_BASE_URL=https://wallos.example.com
WALLOS_API_KEY=the API key from the profile page
```

## Running

With no arguments the server uses stdio. Add `http` to serve the same process over HTTP. The endpoint is `http://127.0.0.1:8000/mcp`. By default it listens only on this machine. HTTP is stateless and returns JSON instead of server-sent events. A `.env` file in the current directory fills in variables that are not already set.

```
uv run wallos-mcp
uv run wallos-mcp http
uv run wallos-mcp http --host 127.0.0.1 --port 8000
```

Connect from Cursor over stdio:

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

To connect over HTTP, start the server first, then pass the URL. Keep the API key in the server environment, not in the client.

```json
{
  "mcpServers": {
    "wallos": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

Before adding or updating, pass the ids returned by the list tools.
