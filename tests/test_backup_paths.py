import sqlite3
from pathlib import Path

import pytest

from learningloop.backup import BackupError, backup_database, restore_database


@pytest.mark.parametrize("operation", ["backup", "restore"])
@pytest.mark.parametrize("target_kind", ["same", "relative", "hardlink"])
def test_database_copy_rejects_same_file_before_opening_sqlite(
    tmp_path, monkeypatch, operation, target_kind
):
    source = tmp_path / "source.db"
    with sqlite3.connect(source) as conn:
        conn.execute("CREATE TABLE marker(value TEXT)")
        conn.execute("INSERT INTO marker VALUES('preserved')")
    original = source.read_bytes()
    if target_kind == "same":
        destination = source
    elif target_kind == "relative":
        monkeypatch.chdir(tmp_path)
        destination = Path(".") / "source.db"
    else:
        destination = tmp_path / "alias.db"
        destination.hardlink_to(source)

    def unexpected_connection(*args, **kwargs):
        pytest.fail("same-file copies must fail before opening SQLite connections")

    monkeypatch.setattr("learningloop.backup.sqlite3.connect", unexpected_connection)
    with pytest.raises(BackupError, match="different files"):
        if operation == "backup":
            backup_database(source, destination)
        else:
            restore_database(source, destination, confirm=True)
    assert source.read_bytes() == original


@pytest.mark.parametrize("operation", ["backup", "restore"])
def test_missing_copy_source_does_not_create_destination(tmp_path, operation):
    source = tmp_path / "missing.db"
    destination = tmp_path / "nested" / "target.db"
    with pytest.raises(BackupError, match="does not exist"):
        if operation == "backup":
            backup_database(source, destination)
        else:
            restore_database(source, destination, confirm=True)
    assert not destination.parent.exists()
