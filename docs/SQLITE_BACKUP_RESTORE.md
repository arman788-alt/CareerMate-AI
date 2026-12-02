# SQLite and Resume File Backup / Restore

This guide covers the current single-instance SQLite setup. The database and resume files are separate data stores and both need protected backups for a complete recovery.

## Resume privacy

- Resume files are saved beneath `backend/private_media/` with generated storage names.
- Django does not expose `MEDIA_ROOT` as a public/static URL. Downloads go through the authenticated resume API, which checks that the requester owns the resume.
- Uploads are restricted to PDF files up to 5 MB. API responses do not expose the underlying storage path.
- `private_media/` is ignored by Git. Never move it into `frontend/public/`, `staticfiles/`, or another publicly served directory.
- The current local filesystem storage is suitable for development and a protected single host. Production needs a private storage target with restricted access, encryption at rest, retention rules, and a separately tested restore procedure.

## Create a SQLite backup

From PowerShell:

```powershell
cd D:\CareerMate-AI\backend
.\.venv\Scripts\python.exe manage.py backup_sqlite
```

By default, this writes a timestamped backup under `backend/backups/`. Choose a protected destination outside the repository for operational backups:

```powershell
.\.venv\Scripts\python.exe manage.py backup_sqlite --destination E:\CareerMate-Backups\careermate-2026-11-26.sqlite3
```

The command uses SQLite's online backup API, checks `PRAGMA integrity_check`, and refuses to replace an existing file or the configured live database. The local `backups/` folder is ignored by Git. For real recovery, keep copies on a separate protected device or backup service, encrypt them at rest, restrict access, and define a retention schedule. Windows file permissions must be set on the backup destination by the machine administrator.

## Restore rehearsal to a new file

Never rehearse by restoring over the configured database. Pick a destination filename that does not already exist:

```powershell
.\.venv\Scripts\python.exe manage.py restore_sqlite_backup `
  --source E:\CareerMate-Backups\careermate-2026-11-26.sqlite3 `
  --destination $env:TEMP\careermate-restore-check.sqlite3
```

The restore command opens the backup read-only, checks its integrity, writes a new database file, validates the restored copy, and refuses to overwrite the configured database or an existing destination. To check migrations against the restored copy, temporarily point Django at it in the same PowerShell session:

```powershell
$env:DATABASE_NAME = "$env:TEMP\careermate-restore-check.sqlite3"
.\.venv\Scripts\python.exe manage.py migrate --check
Remove-Item Env:DATABASE_NAME
```

Do not connect the restored copy to a public server. Remove the temporary database after the rehearsal using Windows Explorer once it is no longer needed.

## Back up resume files as well

The SQLite backup contains resume metadata, not resume bytes. Copy `backend/private_media/` separately to the same protected backup location using an encrypted, access-controlled method. Use a copy operation that does not delete older backups. If the application is running, coordinate database and file backups so the database snapshot and file snapshot represent a compatible point in time. Test restoring the files into a private storage directory and verify download through the authenticated API.

## Current operational limits

- This repository does not schedule backups or configure an off-site backup service.
- No backup has been copied to an external destination in this development environment.
- The file-backup and authenticated-download recovery rehearsal is still required before production.
- SQLite remains a single-instance database here; review write concurrency and deployment topology before scaling horizontally.
