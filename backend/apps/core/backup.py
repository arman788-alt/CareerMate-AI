import os
import sqlite3
from contextlib import closing
from pathlib import Path


def create_sqlite_backup(source_connection: sqlite3.Connection, target_path: Path) -> None:
    """Write a consistent SQLite snapshot without replacing an existing file."""
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(target_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)

    try:
        with closing(sqlite3.connect(target_path)) as backup_connection:
            source_connection.backup(backup_connection)
            integrity = backup_connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise sqlite3.DatabaseError("SQLite integrity check failed.")
    except Exception:
        target_path.unlink(missing_ok=True)
        raise


def restore_sqlite_backup(source_path: Path, target_path: Path) -> None:
    """Restore a backup to a new file, keeping the source backup read-only."""
    source_path = Path(source_path).resolve()
    target_path = Path(target_path).resolve()
    if source_path == target_path:
        raise ValueError("Restore destination must differ from the backup file.")
    if not source_path.is_file():
        raise FileNotFoundError("SQLite backup file was not found.")

    source_uri = f"{source_path.as_uri()}?mode=ro"
    with closing(sqlite3.connect(source_uri, uri=True)) as source_connection:
        integrity = source_connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise sqlite3.DatabaseError("Source backup integrity check failed.")
        create_sqlite_backup(source_connection, target_path)
