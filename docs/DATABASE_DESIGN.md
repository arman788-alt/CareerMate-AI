# Database Design

## 1. Database choice

SQLite is the primary relational database. Django's ORM and migration framework provide the application interface; avoid raw SQLite-specific SQL unless needed and documented. Protect the database file with filesystem permissions, exclude it and backups from Git, and never serve it as a static/download file. Use Django transactions and database constraints for key invariants.

SQLite is simple and has no separate database server to install, making it suitable for development and modest single-instance use. It has different write-concurrency and deployment characteristics from a server database. Measure expected access patterns and rehearse backup/restore. If concurrent writes or multi-instance deployment exceed its fit, plan and validate a migration to a server database; ORM use reduces coupling but does not remove migration work.

Store resume bytes in private file/object storage, not SQLite. Store metadata and an opaque storage key in the database. Use UTC timestamps and Django-managed primary keys; keep fields portable across Django-supported databases where practical.

## 2. ER diagram

```mermaid
erDiagram
  USER ||--o| CANDIDATE_PROFILE : has
  UNIVERSITY ||--o{ DEPARTMENT : contains
  DEPARTMENT ||--o{ CANDIDATE_PROFILE : current_department
  USER ||--o{ COMPANY_MEMBERSHIP : joins
  COMPANY ||--o{ COMPANY_MEMBERSHIP : has
  CANDIDATE_PROFILE ||--o{ PROFILE_SKILL : lists
  SKILL ||--o{ PROFILE_SKILL : referenced_by
  CANDIDATE_PROFILE }o--o{ CAREER_INTEREST : explores
  CANDIDATE_PROFILE ||--o{ EDUCATION : records
  UNIVERSITY ||--o{ EDUCATION : awards
  CANDIDATE_PROFILE ||--o{ EXPERIENCE : records
  CANDIDATE_PROFILE ||--o{ PROJECT : creates
  PROJECT }o--o{ SKILL : uses
  CANDIDATE_PROFILE ||--o{ RESUME : owns
  COMPANY ||--o{ JOB : publishes
  JOB ||--o{ JOB_SKILL : requires
  SKILL ||--o{ JOB_SKILL : referenced_by
  CANDIDATE_PROFILE ||--o{ APPLICATION : submits
  JOB ||--o{ APPLICATION : receives
  RESUME o|--o{ APPLICATION : attached_to
  APPLICATION ||--o{ APPLICATION_STATUS_HISTORY : changes
  USER ||--o{ NOTIFICATION : receives
  APPLICATION ||--o{ NOTIFICATION : relates_to
  CANDIDATE_PROFILE ||--o{ AI_ANALYSIS : requests
  USER ||--o{ AUDIT_EVENT : performs
```

## 3. Tables and key fields

`PK` is primary key; `FK` is foreign key. Add `created_at` and `updated_at` to mutable records as appropriate. Exact field lengths/types are finalized during implementation.

### Identity and candidate data

| Table | Main fields and constraints |
|---|---|
| `users` | `id` PK; normalized `email` unique; Django `password` hash; role choices (`student`, `recruiter`, `administrator`); `is_active`; `email_verified` flag plus nullable `email_verified_at` timestamp. Use a custom Django user model before first migration. |
| `universities` | `id` PK; unique normalized name. Shared institution catalogue. |
| `departments` | `id` PK; university FK; name; unique (`university_id`, `name`). |
| `candidate_profiles` | `id` PK; unique `user_id` FK; current department FK; phone, location, headline, summary, CGPA, graduation year, portfolio URL, timestamps. University is derived through department. |
| `skills` | `id` PK; normalized unique name. Shared skill catalogue. |
| `profile_skills` | `id` PK; profile and skill FKs; proficiency (`beginner`, `intermediate`, `advanced`, `expert`); unique (`profile_id`, `skill_id`). This through-table carries skill level. |
| `career_interests` | `id` PK; normalized unique name. Candidate profiles reference interests through a many-to-many join table. |
| `education` | `id` PK; profile and university FKs; optional department FK; qualification, field of study, start year, graduation year, CGPA, current flag, description. |
| `work_experiences` | `id` PK; profile FK; company, job title, description, start/end dates, current flag. |
| `projects` | `id` PK; profile FK; title, description, project URL, repository URL, timestamps. Projects and skills have a many-to-many relation. |
| `resumes` | `id` PK; profile FK; private `file` storage key, original filename, upload time. PDF bytes are stored in private file storage, not SQLite. |

### Companies, jobs, applications

| Table | Main fields and constraints |
|---|---|
| `companies` | `id` PK; name, description, website, location, active flag, timestamps. The initial owner is represented by a membership. |
| `company_memberships` | `id` PK; company and user FKs; membership role (`owner`, `recruiter`, `viewer`); active flag and creation time; unique (`company_id`, `user_id`). |
| `jobs` | `id` PK; company and creator FKs; title, description, education/experience requirements, minimum experience years, employment type, work mode, location, optional salary bounds/currency, application deadline, status (`draft`, `published`, `closed`, `archived`), timestamps. |
| `job_skills` | `id` PK; job and skill FKs; type (`required`, `preferred`); unique (`job_id`, `skill_id`). |
| `applications` | `id` PK; job, candidate profile, optional resume FKs; cover letter; status (`submitted`, `under_review`, `shortlisted`, `rejected`, `withdrawn`, `hired`); submitted/updated timestamps; unique (`job_id`, `candidate_profile_id`). |
| `application_status_history` | `id` PK; application and actor FKs; old/new status and changed timestamp. Each submission/status change creates a history record. |
| `notifications` | `id` PK; recipient and optional actor user FKs; application FK; type (`application_submitted`, `application_status_changed`); bounded message text; read flag and nullable read timestamp; created timestamp. Deleting an application removes its notifications; deleting a user removes their received notifications. |

### Recommendations, AI, audit

| Table | Main fields and constraints |
|---|---|
| `ai_analyses` | `id` PK; candidate FK; kind (`resume`, `career`, `skill_gap`, `roadmap`); optional resume/job FKs; status; structured result; provider/model identifier (not secret); prompt/schema version; request/completion timestamps; safe error category. Retention policy required. |
| `audit_events` | `id` PK; optional actor FK; action, entity type/id, timestamp, and safe JSON metadata. Exclude credentials, contact details, and raw resume/prompt content. Append-only by application policy. |

## 4. Relationships

- One user has zero or one candidate profile; each candidate profile belongs to one user.
- Users and companies have a many-to-many relationship through memberships, which define recruiter scope. Company registration creates an owner membership.
- Candidate profiles and skills are many-to-many through `candidate_skills`; jobs and skills through `job_skills`.
- Candidate profiles and jobs are many-to-many through applications, unique per pair.
- A candidate may own multiple resumes; an application references at most one selected resume.
- Each application can produce notifications for the candidate or the company's active hiring team. Notifications are private to their recipient and never require an external delivery provider.
- Local job recommendation and skill-gap scores are calculated on request from profile and public job records. They are not persisted, so this implementation has no recommendation table or migration. AI analyses can optionally reference jobs/resumes if persistence is introduced under a documented retention policy.

## 5. Integrity and indexes

Enforce uniqueness for normalized email, company slug, profile-user relation, skill names, company memberships, candidate/job application pair, and candidate/job skill pairs. Use transactions for application submission and status changes. Validate state transitions in domain services. Use appropriate `PROTECT`, `SET_NULL`, or explicit anonymization for records that need audit history rather than blindly cascading deletes.

Candidate indexes: profile/user unique; candidate skill profile+skill and skill+proficiency; education/experience profile. Company/job indexes: membership company/user unique and user/active; jobs company/status, status/deadline, location, employment type/work mode; job skills job/skill. Application indexes: candidate/submitted time, job/status, and unique job/candidate. Notification indexes: recipient/read/created time for the unread count and inbox list. Add analysis/recommendation candidate/time indexes and audit entity/time and actor/time indexes as query needs emerge.

SQLite-specific considerations: keep write transactions short; avoid relying on parallel write throughput; use supported constraints and indexes; choose a backup method that is safe for a live database (or stop writes during file copy); verify restore. Do not assume a raw copy is consistent while writes are active.

## 6. Privacy and lifecycle

Passwords are hashed with Django's configured password hasher. Resume files are stored under `backend/private_media/`, are not served as static/public media, and are downloaded only through an ownership-checked API. SQLite backups use the online backup API and are verified with `PRAGMA integrity_check`; a restore command writes to a new file and refuses to overwrite the configured database. Resume bytes still need a separate private-storage backup. See [SQLite backup and restore](SQLITE_BACKUP_RESTORE.md). AI payloads contain minimum needed data and logs omit raw prompts and resume contents. Define retention, user export/deletion, anonymization, and backup protections before production.
