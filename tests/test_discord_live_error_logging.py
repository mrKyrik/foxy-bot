"""GET /api/discord-roles and /api/discord-members error-branch logging tests (t_85ea5647).

main.py:1642/1663 print -> logger.error(..., exc_info=True) conversion:
- Return contract unchanged: error branches return {"roles": []} / [], the exception
  text does not leak into the result; the error is logged with exc_info.
- Handlers are called directly; requests.get is mocked to raise.
"""
import logging

from unittest.mock import patch

from web.api import main as api_main


def _error_records(caplog):
    return [r for r in caplog.records if r.levelno == logging.ERROR]


def test_roles_fetch_error_returns_empty_and_logs(monkeypatch, caplog):
    monkeypatch.setenv("DISCORD_TOKEN", "test-token")
    with patch.object(api_main.requests, "get",
                      side_effect=ConnectionError("SECRET_ROLES_DOWN")), \
            caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result = api_main.get_discord_roles("g1", _={})

    assert result == {"roles": []}
    assert "SECRET_ROLES_DOWN" not in str(result)
    errors = _error_records(caplog)
    assert len(errors) == 1
    assert "Roles fetch error" in errors[0].getMessage()
    assert errors[0].exc_info is not None
    assert errors[0].exc_info[0] is ConnectionError


def test_members_fetch_error_returns_empty_and_logs(monkeypatch, caplog):
    monkeypatch.setenv("DISCORD_TOKEN", "test-token")
    with patch.object(api_main.requests, "get",
                      side_effect=ConnectionError("SECRET_MEMBERS_DOWN")), \
            caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result = api_main.get_discord_members("g1", _={})

    assert result == []
    assert "SECRET_MEMBERS_DOWN" not in str(result)
    errors = _error_records(caplog)
    assert len(errors) == 1
    assert "Members fetch error" in errors[0].getMessage()
    assert errors[0].exc_info is not None
    assert errors[0].exc_info[0] is ConnectionError
