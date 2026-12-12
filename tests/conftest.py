import pytest

from wallos_mcp.client import set_client


@pytest.fixture(autouse=True)
def _reset_client():
    set_client(None)
    yield
    set_client(None)
