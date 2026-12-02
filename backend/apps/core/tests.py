from rest_framework.test import APITestCase


class HealthCheckTests(APITestCase):
    def test_health_endpoint_reports_database_connection(self):
        response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from django.test import SimpleTestCase

from apps.core.backup import create_sqlite_backup, restore_sqlite_backup


class SQLiteBackupTests(SimpleTestCase):
    def test_backup_is_consistent_and_does_not_replace_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "source.sqlite3"
            backup_path = Path(directory) / "nested" / "backup.sqlite3"
            with closing(sqlite3.connect(source_path)) as source:
                source.execute("CREATE TABLE sample_record (value TEXT NOT NULL)")
                source.execute("INSERT INTO sample_record (value) VALUES (?)", ("example",))
                source.commit()
                create_sqlite_backup(source, backup_path)

            with closing(sqlite3.connect(backup_path)) as backup:
                self.assertEqual(
                    backup.execute("PRAGMA integrity_check").fetchone()[0], "ok"
                )
                self.assertEqual(
                    backup.execute("SELECT value FROM sample_record").fetchone()[0],
                    "example",
                )

            restored_path = Path(directory) / "restore" / "restored.sqlite3"
            restore_sqlite_backup(backup_path, restored_path)
            with closing(sqlite3.connect(restored_path)) as restored:
                self.assertEqual(
                    restored.execute("SELECT value FROM sample_record").fetchone()[0],
                    "example",
                )

            with closing(sqlite3.connect(source_path)) as source:
                with self.assertRaises(FileExistsError):
                    create_sqlite_backup(source, backup_path)
            with closing(sqlite3.connect(backup_path)) as backup:
                self.assertEqual(
                    backup.execute("SELECT value FROM sample_record").fetchone()[0],
                    "example",
                )
