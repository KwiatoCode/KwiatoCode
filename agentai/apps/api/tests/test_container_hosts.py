import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.health import router
from app.settings import allowed_hosts


@pytest.mark.parametrize("mode,host,code", [
    ("0", "api", 400), ("1", "api", 200), ("true", "api", 400),
    ("1", "api.evil.example", 400), ("1", "untrusted.example", 400),
    ("0", "127.0.0.1", 200), ("1", "127.0.0.1", 200),
    ("0", "localhost", 200), ("1", "localhost", 200),
])
def test_explicit_container_host(
    monkeypatch: pytest.MonkeyPatch, mode: str, host: str, code: int,
) -> None:
    monkeypatch.setenv("AGENTAI_CONTAINER_MODE", mode)
    app = FastAPI()
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts())
    app.include_router(router)
    with TestClient(app, base_url=f"http://{host}") as client:
        assert client.get("/health").status_code == code
