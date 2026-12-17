import pytest
from tools import start_api


def setup_start(monkeypatch):
    events = []
    monkeypatch.setattr(start_api, "get_engine", lambda: object())
    monkeypatch.setattr(start_api, "initialize_owner", lambda _: events.append("owner"))
    monkeypatch.setattr(start_api, "internet_mode", lambda: False)
    monkeypatch.setattr(start_api, "upgrade_database", lambda: events.append("upgrade"))
    monkeypatch.setattr(start_api, "check_database", lambda _: events.append("check"))
    def exec_stub(*_):
        raise RuntimeError("EXEC-STUB")
    monkeypatch.setattr(start_api.os, "execv", exec_stub)
    return events


def test_start_does_not_implicitly_migrate(monkeypatch):
    events = setup_start(monkeypatch)
    monkeypatch.delenv("AGENTAI_APPLY_MIGRATIONS", raising=False)
    with pytest.raises(RuntimeError, match="EXEC-STUB"):
        start_api.main()
    assert events == ["check", "owner"]


def test_migration_requires_explicit_switch(monkeypatch):
    events = setup_start(monkeypatch)
    monkeypatch.setenv("AGENTAI_APPLY_MIGRATIONS", "1")
    with pytest.raises(RuntimeError, match="EXEC-STUB"):
        start_api.main()
    assert events == ["upgrade", "owner"]


def test_old_schema_stops_without_writes(monkeypatch):
    events = setup_start(monkeypatch)
    monkeypatch.delenv("AGENTAI_APPLY_MIGRATIONS", raising=False)
    def old_schema(_):
        raise RuntimeError("Old schema")
    monkeypatch.setattr(start_api, "check_database", old_schema)
    with pytest.raises(SystemExit) as error:
        start_api.main()
    assert error.value.code == 1 and events == []
