# API Design

## 1. Conventions

- Base path `/api/v1/`; JSON over HTTPS; multipart only for resume uploads.
- Protected endpoints use bearer JWT access credentials. Use bounded access lifetime, revocable refresh, and a secure browser storage strategy. No AI key is sent to the client.
- Use one consistent opaque ID format, ISO 8601 UTC timestamps, pagination (`page`, bounded `page_size`), and allowlisted filters/order fields.
- Enforce role, ownership, company membership, and state checks server-side. Return only authorized fields.
- Consistent error example: `{"error":{"code":"validation_error","message":"Please correct the submitted fields.","fields":{"email":["Enter a valid email address."]}}}`. Never return stack traces/secrets.
- Status codes: `200` read/update, `201` create, `202` queued request, `204` no-content success, `400` invalid input, `401` unauthenticated, `403` forbidden, `404` missing/concealed private resource, `409` conflict, `429` throttled, `502/503` AI upstream failure.

## 2. Authentication

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/auth/register/` | Public | Register candidate or recruiter |
| POST | `/auth/login/` | Public | Authenticate and issue credentials |
| POST | `/auth/token/refresh/` | Refresh credential | Refresh/rotate access |
| POST | `/auth/logout/` | Authenticated | Revoke refresh/session |
| POST | `/auth/password-reset/` | Public | Request reset without account enumeration |
| POST | `/auth/password-reset/confirm/` | Reset token | Set new password |
| POST | `/auth/email-verification/` | Public | Request a verification link for an email |
| POST | `/auth/email-verification/confirm/` | Public | Mark the account verified |
| GET | `/auth/me/` | Authenticated | Current safe identity and role |

Password reset requests accept `{"email": "..."}` and always return the same generic `200` message for any syntactically valid address. Confirmation accepts `{"uid": "...", "token": "...", "password": "...", "password_confirm": "..."}` and returns `200` on success or a generic `400` invalid-link error. Links are delivered with the token in a URL fragment; no token or user detail is returned in an API response.

Email verification follows the same non-enumerating pattern. `POST /auth/email-verification/` accepts `{"email": "..."}` and always returns the same generic `200` message; a link is sent only when an active, unverified account matches. `POST /auth/email-verification/confirm/` accepts `{"uid": "...", "token": "..."}` and returns `200` or a generic `400` invalid-link error. Verification tokens use a separate salt from password-reset tokens. `/auth/me/` exposes `email_verified`. When `REQUIRE_EMAIL_VERIFICATION=true`, registration sends a verification link and returns `{"user": {...}, "verification_required": true}` without tokens, and login returns `403` until the address is verified; the default is `false` for local development, where registration behaves as before. A data migration marks accounts created before this field existed as verified so enabling enforcement does not lock out existing users; new accounts still start unverified. Both verification routes are rate-limited.

## 3. Candidate profile and taxonomy

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET, POST, PUT, PATCH | `/candidate/profile/` | Candidate, own | Read/create/update own profile and academic summary |
| GET, POST | `/candidate/skills/` | Candidate, own | List/add skills |
| PATCH, DELETE | `/candidate/skills/{id}/` | Candidate, own | Update/remove skill entry |
| GET, POST | `/candidate/education/` | Candidate, own | List/add education |
| PATCH, DELETE | `/candidate/education/{id}/` | Candidate, own | Update/remove education |
| GET, POST | `/candidate/experience/` | Candidate, own | Manage experience (optional initial scope) |
| GET, POST | `/candidate/resumes/` | Candidate, own | List/upload private PDF resume |
| GET, DELETE | `/candidate/resumes/{id}/` | Candidate, own | Read metadata/delete own resume |
| GET | `/candidate/resumes/{id}/download/` | Candidate, own | Download own private resume |
| GET, POST | `/candidate/projects/` | Candidate, own | List/add portfolio projects |
| GET, PATCH, DELETE | `/candidate/projects/{id}/` | Candidate, own | Read/update/remove own project |
| GET | `/skills/` | Public/authenticated subset | Search skill catalogue |

Validate uploaded content and size; extension alone is not sufficient. Protect SQLite and media paths from download exposure.

Implementation note: `GET /skills/` is public and read-only, returns only `id` and `name`, is paginated (default 20 with `page_size` capped at 100), and supports `search` on the name plus allowlisted `ordering` (`name`, `-name`). Skill records are still created implicitly and normalized when a candidate profile or job is saved, so the catalogue reflects names already in use.

## 4. Companies and memberships

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET, POST | `/companies/` | Recruiter | List accessible companies/create company |
| GET, PATCH | `/companies/{id}/` | Authorized member | Read/update company |
| GET | `/companies/{id}/members/` | Company owner/admin | List members |
| POST | `/companies/{id}/invitations/` | Company owner/admin | Invite member |
| PATCH, DELETE | `/companies/{id}/members/{member_id}/` | Company owner/admin | Change membership/remove member |

An initial version may simplify invitations, but company ownership checks remain mandatory.

Implementation note: invitations are currently simplified to a direct add of an existing active recruiter account by email. `GET/POST /companies/{id}/members/` lists and adds members, and `GET/PATCH/DELETE /companies/{id}/members/{member_id}/` reads, changes, or removes a membership. Only an active owner of that company can use these routes (returned as `404` to everyone else). Duplicate memberships and non-recruiter or inactive accounts are rejected with `400`. Role changes and removals cannot leave the company without at least one active owner. Email delivery for invitations remains deferred until a provider is selected.

Company registration creates an owner membership for the authenticated recruiter. Company lists and details are restricted to active memberships; only owners and recruiter members can make changes.

## 5. Jobs and applications

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/jobs/` | Public/authenticated | Browse published open jobs with filters |
| GET | `/jobs/{id}/` | Public/authenticated | Job detail |
| POST | `/companies/{company_id}/jobs/` | Authorized recruiter | Create draft |
| GET | `/recruiter/jobs/` | Authorized recruiter | List jobs in member companies |
| GET, PATCH, DELETE | `/recruiter/jobs/{id}/` | Authorized recruiter | Read/update/archive authorized job |
| POST | `/recruiter/jobs/{id}/publish/` | Authorized recruiter | Publish after validation |
| POST | `/recruiter/jobs/{id}/close/` | Authorized recruiter | Stop applications |
| POST | `/jobs/{id}/applications/` | Candidate | Apply to open job |
| GET | `/candidate/applications/` | Candidate, own | List own applications |
| GET | `/candidate/applications/{id}/` | Candidate, own | Application and visible history |
| GET | `/recruiter/jobs/{job_id}/applications/` | Authorized recruiter | List applications to job |
| GET | `/recruiter/applications/{id}/` | Authorized recruiter | Review application |
| PATCH | `/recruiter/applications/{id}/status/` | Authorized recruiter | Allowed status transition |
| POST | `/candidate/applications/{id}/withdraw/` | Candidate, own | Withdraw eligible application |

Reject duplicate applications and submissions to closed/expired jobs. Scope recruiter querysets by company membership before resolving objects.

Job search supports `employment_type`, `work_mode`, and `location` filters, free-text `search`, allowlisted ordering, and page-number pagination. Job fields include required/preferred skills, education and experience requirements, minimum experience years, salary bounds/currency, work mode, location, and application deadline. DELETE archives the posting so application records and history remain available.

Application states are `submitted`, `under_review`, `shortlisted`, `rejected`, `withdrawn`, and `hired`. Recruiters can move submitted applications to review, shortlist, or reject; reviewed/shortlisted applications can move between review/shortlist or to rejected/hired. Candidates can withdraw before a terminal result. Every state change is recorded in status history. Recruiter application responses omit candidate email and phone by default. When an application includes a resume, its download route is scoped to the authorized job: `/recruiter/applications/{id}/resume/`.

Applying requires a resume owned by that candidate; the cover letter is optional. Removing a resume later preserves the application while clearing its resume reference.

### In-app notifications

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/notifications/` | Authenticated, own | Paginated notification list; optional `is_read` query filter (true/false) |
| GET | `/notifications/unread-count/` | Authenticated, own | Return `{"unread_count": <number>}` |
| POST | `/notifications/{id}/read/` | Authenticated, own | Mark one notification as read |
| POST | `/notifications/read-all/` | Authenticated, own | Mark all own unread notifications as read |

Notifications are created inside the same transaction as the application event. A new application notifies the company's active owners and recruiter members; a recruiter status change notifies the candidate; a candidate withdrawal notifies the company team. Viewers, inactive memberships, inactive accounts, and the acting user are excluded. Messages contain only the job title, candidate display name, and new status, with no email delivery, phone number, resume content, or external provider. List and read endpoints are scoped to `request.user`, so another user's notification returns `404`. The notification panel in the student and recruiter workspaces reads these endpoints.

## 6. Matching and AI guidance

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/candidate/recommendations/jobs/` | Candidate, own | Paginated ranked open jobs and score factors; computed locally per request |
| POST | `/candidate/career-recommendations/` | Candidate, own | Request career suggestions |
| POST | `/candidate/skill-gap/` | Candidate, own | Compare own profile with a selected public open job (`job_id`) |
| POST | `/candidate/ai/resume-analysis/` | Candidate, own | Analyze selected owned resume |
| POST | `/candidate/ai/resume-improvement/` | Candidate, own | Get tailored resume improvement suggestions |
| POST | `/candidate/ai/learning-roadmap/` | Candidate, own | Generate target-role learning plan |
| POST | `/candidate/ai/job-resume-comparison/` | Candidate, own | Compare owned resume with a public open job |

These AI endpoints process requests synchronously and return a schema-validated JSON result. Resume requests include `resume_id`; career guidance accepts an optional `question`; roadmaps require `target_role` and accept optional `job_id`, `timeframe_weeks` (1–52), and `hours_per_week` (1–80); improvement accepts optional `target_role` and `focus_areas`; comparison requires `resume_id` and `job_id`. Resumes must belong to the authenticated candidate, and job context is limited to published, open jobs.

AI is called only from Django through the provider router. Configure `AI_PRIMARY_PROVIDER=gemini`, `AI_FALLBACK_PROVIDER=groq`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GROQ_API_KEY`, and `GROQ_MODEL` in the backend environment. The default model IDs are `gemini-3.5-flash-lite` and `openai/gpt-oss-20b`; model access and free quotas depend on the provider account. Gemini's free tier may use prompts to improve Google products, so the consent text warns students before sharing. Responses are not saved to profile records. Career guidance and roadmaps may be cached in backend memory for five minutes; resume-based responses are not cached. Resume parsing is capped by PDF pages and extracted characters; email addresses and phone numbers are removed before transmission. Requests are limited to five per user per day, transient rate-limit/server failures get at most one short retry, and provider failures can fall back to the configured backup. Oversized request bodies receive `413`. Provider output is validated against feature-specific schemas. Automated tests use mock providers and make no external calls.

Job recommendations and skill-gap comparisons use Scikit-learn locally and do not send profile or resume data to an external provider. Recommendations consider up to 500 currently public jobs and return ten per page (client page size is capped at 30). `POST /candidate/skill-gap/` accepts `{"job_id": <open job id>}`. The score combines proficiency-weighted required/preferred skill coverage (75%) and TF-IDF text similarity (25%); it is an informational ranking, not a hiring probability. Computed results are not stored, so no recommendation table or refresh endpoint is required.

## 7. Administration

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/admin/users/` | Admin | Search users |
| GET, PATCH | `/admin/users/{id}/` | Admin | Review/update permitted account state |
| GET | `/admin/companies/` | Admin | Review companies |
| PATCH | `/admin/companies/{id}/status/` | Admin | Approve/suspend |
| GET | `/admin/jobs/` | Admin | Review jobs |
| PATCH | `/admin/jobs/{id}/status/` | Admin | Moderate job |
| GET | `/admin/analytics/summary/` | Admin | Aggregate counts/trends |
| GET | `/admin/audit-events/` | Admin | Review audited actions |

The user-management API supports `search` (email/name), `role`, and `is_active` filters on `GET /admin/users/`. `PATCH /admin/users/{id}/` accepts only `role` (`student` or `recruiter`) and/or `is_active`. Passwords, staff flags, and superuser flags are never writable here. Administrator accounts cannot be edited through this API, and an admin role cannot be assigned through it. Successful changes create an audit event containing the changed state fields, without copying email or other contact data into the audit metadata.

Company administration supports paginated `search` (company name/location) and `is_active` filtering on `GET /admin/companies/`. `PATCH /admin/companies/{id}/status/` accepts only `is_active`; a successful status change records the old and new state in the audit trail. The list exposes basic public company profile fields and an active recruiter count, not membership details. Inactive companies' jobs are excluded from public job listings by the existing job query.

Job administration supports paginated `search` (title/company/location), `status`, and `company_id` filtering on `GET /admin/jobs/`. The list returns moderation fields and does not include full job descriptions or recruiter identity. `PATCH /admin/jobs/{id}/status/` accepts only `status`: published jobs can be closed or archived; draft jobs can be archived; closed jobs can be returned to draft or archived; archived jobs can be restored to draft. Admins cannot publish jobs or edit job content through this moderation endpoint. Every actual transition is recorded in the audit trail.

`GET /admin/analytics/summary/` returns aggregate user, company, job, and application totals, status distributions, the count of administrative audit events in the last seven days, and daily job/application counts for that period. It does not return user identities, resumes, profile details, or job descriptions.

`GET /admin/audit-events/` returns a paginated, read-only audit history. It supports `search` (actor name or record ID) and filters for `entity_type` and `action`. The response shows the actor's display name, event/action, record reference, timestamp, and only allowlisted status deltas; it never returns email addresses or arbitrary audit metadata.

## 8. Role and ownership matrix

| Resource/action | Anonymous | Candidate | Recruiter | Admin |
|---|---:|---:|---:|---:|
| Browse published open jobs | Read | Read | Read | Read |
| Manage profile, skills, education, resumes | — | Own only | — | Limited audited support access |
| Apply/view applications | — | Own only | — | Audited operational access as needed |
| Manage company | — | — | Authorized company | Moderate/manage |
| Create/manage job | — | — | Authorized company | Moderate/manage |
| Review applications | — | — | Authorized jobs | Audited operational access |
| Personal AI guidance | — | Own only | — | No default access to private result |
| Platform account/content administration | — | — | — | Yes, audited |

## 9. Security and operations

Use CORS allowlists; apply throttling to login, reset, uploads, applications, and AI; cap expensive queries and payloads; do not log auth headers, tokens, passwords, resumes, or full prompts. Publish an OpenAPI schema. Protect the SQLite file and backup copies with host permissions and a documented backup/restore process. Consider database migration if concurrency requirements exceed SQLite's operating envelope.
