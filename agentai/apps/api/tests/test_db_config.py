from pathlib import Path

import pytest

from app.db.config import DatabaseConfigurationError, database_url


def configure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    password = tmp_path / "password.txt"
    password.write_text("a" * 64, encoding="utf-8")
    monkeypatch.setenv("AGENTAI_DB_PASSWORD_FILE", str(password))
    monkeypatch.setenv("AGENTAI_CONTAINER_MODE", "1")
    monkeypatch.setenv("AGENTAI_DB_HOST", "postgres")
    monkeypatch.setenv("AGENTAI_DB_PORT", "5432")


def test_secret_is_read_without_logging(monkeypatch, tmp_path) -> None:
    configure(monkeypatch, tmp_path)
    url = database_url()
    assert url.drivername == "postgresql+psycopg" and url.host == "postgres"
    assert url.password == "a" * 64 and "a" * 64 not in str(url)


@pytest.mark.parametrize("host", ["evil.example", "postgres.evil", "169.254.169.254"])
def test_external_database_rejected(monkeypatch, tmp_path, host) -> None:
    configure(monkeypatch, tmp_path)
    monkeypatch.setenv("AGENTAI_DB_HOST", host)
    with pytest.raises(DatabaseConfigurationError):
        database_url()


@pytest.mark.parametrize("port", ["0", "65536", "oops"])
def test_bad_port_rejected(monkeypatch, tmp_path, port) -> None:
    configure(monkeypatch, tmp_path)
    monkeypatch.setenv("AGENTAI_DB_PORT", port)
    with pytest.raises(DatabaseConfigurationError):
        database_url()


def test_docker_host_not_allowed_natively(monkeypatch, tmp_path) -> None:
    configure(monkeypatch, tmp_path)
    monkeypatch.setenv("AGENTAI_CONTAINER_MODE", "0")
    with pytest.raises(DatabaseConfigurationError):
        database_url()


def test_no_implicit_password(monkeypatch) -> None:
    monkeypatch.delenv("AGENTAI_DB_PASSWORD_FILE", raising=False)
    with pytest.raises(DatabaseConfigurationError):
        database_url()
