from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from apps.core.backup import restore_sqlite_backup


class Command(BaseCommand):
    help = "Restore a verified SQLite backup to a new database file."

    def add_arguments(self, parser):
        parser.add_argument("--source", required=True, help="Existing SQLite backup file.")
        parser.add_argument("--destination", required=True, help="New SQLite file to create.")

    def handle(self, *args, **options):
        database = connections["default"]
        if database.vendor != "sqlite":
            raise CommandError("This command supports the configured SQLite database only.")
        current_database = Path(database.settings_dict["NAME"]).resolve()
        destination = Path(options["destination"]).expanduser().resolve()
        if destination == current_database:
            raise CommandError("Restore to a separate file; the configured database is protected.")
        try:
            restore_sqlite_backup(options["source"], destination)
        except FileExistsError as error:
            raise CommandError("Restore destination already exists; choose a new file name.") from error
        except (OSError, ValueError) as error:
            raise CommandError(str(error)) from error
        except Exception as error:
            raise CommandError("Could not restore a verified SQLite database copy.") from error
        self.stdout.write(self.style.SUCCESS(f"SQLite restore verified: {destination}"))
