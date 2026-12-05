from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from learningloop import cli
from learningloop.config import Settings
from learningloop.models import EventRecord


@pytest.mark.parametrize("value", ["0", "-1", "1.5", "invalid"])
def test_cleanup_cli_rejects_nonpositive_days_before_loading_settings(monkeypatch, capsys, value):
    monkeypatch.setattr("sys.argv", ["learningloop", "cleanup", "--days", value])

    def unexpected_settings():
        pytest.fail("invalid cleanup arguments must not load settings or open the database")

    monkeypatch.setattr(cli, "get_settings", unexpected_settings)
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    assert "positive integer" in capsys.readouterr().err


@pytest.mark.parametrize("value", [0, -1])
def test_cleanup_settings_reject_nonpositive_retention(tmp_path, value):
    with pytest.raises(ValidationError, match="raw_message_retention_days"):
        Settings(_env_file=None, data_dir=tmp_path, raw_message_retention_days=value)


@pytest.mark.parametrize("value", [0, -1, 1.5, True])
def test_cleanup_rejects_nonpositive_retention_without_deleting_records(db, value):
    db.create_session("cleanup-session")
    message_id = db.add_message("cleanup-session", "user", "keep this message")
    event_id = db.add_event(
        EventRecord(session_id="cleanup-session", run_id="run1", type="started", payload={})
    )

    with pytest.raises(ValueError, match="positive integer"):
        db.cleanup(value)

    assert db.fetch_one("SELECT id FROM messages WHERE id=?", (message_id,))
    assert db.fetch_one("SELECT id FROM events WHERE id=?", (event_id,))


def test_cleanup_positive_retention_only_deletes_expired_records(db):
    db.create_session("cleanup-session")
    old_message_id = db.add_message("cleanup-session", "user", "expired")
    current_message_id = db.add_message("cleanup-session", "user", "current")
    old_event_id = db.add_event(
        EventRecord(session_id="cleanup-session", run_id="old", type="started", payload={})
    )
    current_event_id = db.add_event(
        EventRecord(session_id="cleanup-session", run_id="current", type="started", payload={})
    )
    expired_at = (datetime.now(UTC) - timedelta(days=100)).isoformat()
    with db._connect() as conn:
        conn.execute("UPDATE messages SET created_at=? WHERE id=?", (expired_at, old_message_id))
        conn.execute("UPDATE events SET created_at=? WHERE id=?", (expired_at, old_event_id))
        conn.commit()

    result = db.cleanup(90)

    assert result["messages"] == 1
    assert result["events"] == 1
    assert db.fetch_one("SELECT id FROM messages WHERE id=?", (current_message_id,))
    assert db.fetch_one("SELECT id FROM events WHERE id=?", (current_event_id,))
