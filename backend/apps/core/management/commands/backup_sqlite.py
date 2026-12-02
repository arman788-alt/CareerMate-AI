from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from apps.core.backup import create_sqlite_backup


class Command(BaseCommand):
    help = "Create and integrity-check a consistent SQLite database backup."

    def add_arguments(self, parser):
        parser.add_argument(
            "--destination",
            help="Backup file path. Defaults to backend/backups with a UTC timestamp.",
        )

    def handle(self, *args, **options):
        database = connections["default"]
        if database.vendor != "sqlite":
            raise CommandError("This command supports the configured SQLite database only.")

        source_name = database.settings_dict["NAME"]
        if str(source_name).startswith("file:") or source_name == ":memory:":
            raise CommandError("A file-based SQLite database is required for a backup.")
        source_path = Path(source_name).resolve()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        destination = options["destination"]
        target_path = (
            Path(destination).expanduser().resolve()
            if destination
            else (Path(settings.BASE_DIR) / "backups" / f"careermate-{timestamp}.sqlite3").resolve()
        )
        if target_path == source_path:
            raise CommandError("Backup destination must differ from the live database path.")

        try:
            database.ensure_connection()
            create_sqlite_backup(database.connection, target_path)
        except FileExistsError as error:
            raise CommandError("Backup destination already exists; choose a new file name.") from error
        except OSError as error:
            raise CommandError("Could not create the backup destination directory or file.") from error
        except Exception as error:
            raise CommandError("Could not create a verified SQLite backup.") from error

        self.stdout.write(self.style.SUCCESS(f"SQLite backup verified: {target_path}"))
