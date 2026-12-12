import os

import pytest

from wallos_mcp.server import http_bind, load_local_env, main, parse_args


def test_default_transport_is_stdio() -> None:
    args = parse_args([])
    assert args.transport == "stdio"
    assert args.host is None
    assert args.port is None


def test_http_bind_uses_flags_over_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WALLOS_HTTP_HOST", "10.0.0.1")
    monkeypatch.setenv("WALLOS_HTTP_PORT", "1")
    args = parse_args(["http", "--host", "0.0.0.0", "--port", "9000"])
    assert http_bind(args) == ("0.0.0.0", 9000)


def test_http_bind_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WALLOS_HTTP_HOST", "0.0.0.0")
    monkeypatch.setenv("WALLOS_HTTP_PORT", "9001")
    assert http_bind(parse_args(["http"])) == ("0.0.0.0", 9001)


def test_http_bind_rejects_bad_port_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WALLOS_HTTP_PORT", "nope")
    with pytest.raises(SystemExit, match="整数"):
        http_bind(parse_args(["http"]))


def test_load_local_env_does_not_override(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "WALLOS_BASE_URL=https://from-file.example\nWALLOS_API_KEY=from-file\n# comment\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("WALLOS_BASE_URL", "https://already.example")
    monkeypatch.delenv("WALLOS_API_KEY", raising=False)

    load_local_env(env_file)

    assert os.environ["WALLOS_BASE_URL"] == "https://already.example"
    assert os.environ["WALLOS_API_KEY"] == "from-file"


def test_main_stdio_and_http(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WALLOS_BASE_URL", "https://wallos.example.com")
    monkeypatch.setenv("WALLOS_API_KEY", "secret")
    monkeypatch.setattr("wallos_mcp.server.load_local_env", lambda: None)
    calls: list[dict] = []
    monkeypatch.setattr("wallos_mcp.server.mcp.run", lambda **kwargs: calls.append(kwargs))

    main([])
    main(["http", "--host", "127.0.0.1", "--port", "8765"])

    assert calls == [
        {"transport": "stdio"},
        {
            "transport": "http",
            "host": "127.0.0.1",
            "port": 8765,
            "path": "/mcp",
            "json_response": True,
            "stateless_http": True,
        },
    ]


def test_main_exits_without_wallos_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("wallos_mcp.server.load_local_env", lambda: None)
    monkeypatch.delenv("WALLOS_BASE_URL", raising=False)
    monkeypatch.delenv("WALLOS_API_KEY", raising=False)

    with pytest.raises(SystemExit, match="WALLOS_BASE_URL"):
        main([])
