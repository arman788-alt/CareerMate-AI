# Development Roadmap

## Approach

Build small, reviewable increments. Django owns business rules and permissions; React handles interaction and presentation. Add tests with each feature, especially around access boundaries. Planning should be reviewed before implementation begins.

## Phase 0 — Confirm decisions

- Confirm MVP and user-role model.
- Select framework versions, JWT library, refresh-token strategy, and local setup.
- Confirm SQLite deployment topology, expected concurrent writes, file location, backup and restore procedure, and criteria for moving to a server database.
- Select email delivery, private resume storage, deployment target, AI provider/data terms, privacy jurisdiction, consent, and retention policy.

**Exit:** decisions are recorded, SQLite fit is understood for the expected scale, and no secret is committed.

## Phase 1 — Repository foundation

- Establish backend/frontend roots, local setup guide, environment configuration, health endpoint, and versioned API routing.
- Set up React, Tailwind, routing, shared layout, and API client.
- Add format/lint conventions and CI when repository hosting is ready.

**Exit:** client and API run locally and connect to SQLite using environment-specific settings; secrets are absent from tracked files.

## Phase 2 — Identity and permissions

- Create custom Django user model before initial migration; add roles, JWT auth/refresh/revocation, and password reset.
- Build registration/login/logout/session expiry UI.
- Implement role and ownership permission helpers and admin audit support.
- Write tests for authentication, token behavior, role restrictions, and account enumeration.

**Exit:** API authorization works independently of frontend controls.

## Phase 3 — Candidate profile

- Implement profile, skills, education, and optional experience APIs/UI.
- Add validation, profile completion, and ownership checks.
- Add private resume upload only after storage, file limits, and access policy are defined.

**Exit:** users manage only their own records and resume files are not publicly addressable.

## Phase 4 — Companies and job lifecycle

- Implement companies and recruiter memberships.
- Add job draft, publish, close, archive, skill requirements, and public search.
- Build recruiter management and candidate discovery pages.
- Review query patterns and indexes; avoid long SQLite write transactions.

**Exit:** recruiters cannot see or alter another company's private jobs; only eligible published jobs are public.

## Phase 5 — Applications

- Implement submission, duplicate prevention, candidate history, recruiter review, status transitions, and withdrawal rules.
- Enforce unique candidate/job application and job closing rules transactionally.
- Add notifications only after a delivery channel and privacy rules are selected.

**Exit:** the end-to-end apply/review workflow and access tests pass.

**Implementation status:** Application submission, duplicate prevention, status history, recruiter review, status transitions, and withdrawal are implemented. In-app notifications now cover new applications, recruiter status changes, and candidate withdrawals. They are private, stored in SQLite, scoped to the recipient, and require no email provider or external delivery service.

## Phase 6 — Explainable matching and skill gaps

- Define a simple, versioned scoring formula using skill overlap and selected preferences.
- Return matched/missing factors and implement job recommendations and skill-gap views.
- Explain relevance score limitations to users.

**Exit:** fixed inputs produce deterministic rankings and the explanation corresponds to the calculation.

## Phase 7 — Modular AI features

- Add provider adapter, environment-based configuration, schemas, timeouts, quotas, throttles, and error mapping.
- Implement consent-aware resume analysis and learning-roadmap requests with reviewable results.
- Track prompt/schema version and use privacy-conscious persistence/logging.
- Test provider timeout, malformed response, and outage using a fake provider.

**Exit:** core flows work when AI is down; secrets never reach the browser or Git.

**Implementation status:** The provider router supports Gemini as primary, optional Groq fallback, and deterministic mock mode. AI request schemas require explicit external-provider consent; transient provider limits get one bounded retry; only non-resume career/roadmap responses are cached briefly. Live provider behavior still requires valid backend keys and should be verified manually from a free-tier account; automated tests never call a provider.

## Phase 8 — Administration and analytics

- Add admin account/content moderation, aggregate metrics, and audit access.
- Restrict privileged actions and avoid exposing personal data in aggregates.

**Exit:** admin actions are permission-gated and audited.

**Implementation status:** Admin user search/filter and limited account role/active-state changes are implemented with audit events. Company search/filter and active/suspended moderation are implemented with audit events; suspended companies are already excluded from public job listings. Job search/filter and audited close/archive/restore-to-draft moderation are implemented; admins cannot publish or edit job content. Aggregate analytics with a seven-day activity trend and a paginated, read-only audit-events API are implemented. Phase 8 acceptance criteria are complete.

## Phase 9 — Hardening and release

- Review accessibility, responsive layout, API docs, security settings, and errors.
- Configure deployment, private storage, SQLite file protection, backups, monitoring, and secret management.
- Rehearse SQLite restore, check query plans and latency under expected usage, and verify no development defaults remain.
- Reassess SQLite concurrency and topology; if requirements exceed its fit, plan a tested migration to a server database before release.

**Implementation status:** Django production security headers, HTTPS redirect, secure session/CSRF cookie, HSTS, trusted CSRF origins, and a static collection directory are now environment-configurable. At deployment, set a private `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, exact `DJANGO_ALLOWED_HOSTS` and HTTPS frontend CORS/CSRF origins; enable HTTPS redirect and secure cookies, and set HSTS only after TLS is working. Run `python manage.py check --deploy` and `python manage.py collectstatic`. A verified SQLite backup and safe restore-to-new-file command plus a runbook are implemented; production backup/restore rehearsal, separate private resume-file backups, deployment, live HTTPS verification, and external private file storage remain open.

**Exit:** SRS acceptance criteria are met and operational recovery is understood.

## Suggested MVP

Phases 1–6 form a manageable university project: auth, profile, jobs, applications, explainable baseline matching, and skill-gap analysis. Add AI analysis and roadmaps after the core workflow is stable. Use SQLite as requested, while explicitly validating deployment and concurrency assumptions.

## Viva explanation in simple language

“The React website shows the screens and sends JSON requests. Django receives each request, checks the user's identity and permissions, applies the career and job rules, and stores the records in SQLite. Resume files live in protected file storage. When a user asks for AI help, Django sends only the needed information through an adapter to an external AI service, checks the response, and returns it as optional advice. This separation makes each part easier to explain, test, and change. SQLite keeps setup simple, while its write and deployment limits need to match the expected size of the application.”
