# CareerMate AI — Repository Instructions

These rules apply to all work in this repository. Read the relevant planning documents in `docs/` before making architectural or domain changes. The documents are the product baseline; this file describes how to implement that baseline.

## 1. Project technology stack

- **Backend:** Python, Django, Django REST Framework (DRF).
- **Frontend:** React.js and Tailwind CSS.
- **Database:** SQLite through Django's ORM and migrations. Do not access the database directly from React.
- **Authentication:** JWT for API authentication, with bounded token lifetimes and a documented refresh/revocation approach.
- **AI:** External AI API accessed only by the backend through a provider-independent integration boundary.
- **Version control:** Git and GitHub.
- **Files:** Resume files belong in private file/object storage; SQLite stores file metadata, not file bytes.

Use the versions and dependencies already selected by the project. Do not upgrade frameworks, replace libraries, or add dependencies without a clear need and discussion first. Keep SQLite's single-instance/write-concurrency constraints in mind; a change to another database is an architectural decision, not a routine implementation detail.

## 2. General engineering rules

- Prefer clear, explicit code that a beginner can explain in a university viva.
- Use descriptive names, small functions, and straightforward control flow. Add abstractions only when they clarify a real repeated responsibility.
- Keep business rules in Django services/domain logic. React may provide helpful UI validation, but the backend remains authoritative.
- Reuse existing components, utilities, and patterns. Search the repository before creating a new file, component, helper, or package.
- Do not create duplicate components, overlapping abstractions, generated artifacts, or unnecessary files.
- Explain important implementation decisions in the final summary or relevant documentation, including why a less complex approach was selected.
- Do not claim a feature is complete unless its behavior has been verified. State what was verified and any remaining limitation.
- Do not modify the planned architecture, role model, API contract, database choice, or major dependencies without discussing the proposed change first.

## 3. Backend coding standards

- Follow Django conventions and PEP 8. Use type hints for service/helper functions when they improve clarity; do not add ceremony that obscures simple code.
- Keep views/endpoints thin: parse and validate input, call domain logic, and serialize the result. Put multi-step business rules in focused service functions or domain modules.
- Use Django models for persistence and migrations for every schema change. Do not modify an already-applied migration to change history; create a new migration.
- Validate at the API boundary and enforce important invariants in domain logic and database constraints where practical.
- Use transactions for operations that must succeed or fail together, such as application submission and status transitions. Keep SQLite write transactions short.
- Avoid raw SQL unless ORM use is inadequate; document why and test database-specific behavior.
- Do not put secrets, credentials, environment-specific URLs, or personal data in source code or logs.

## 4. Django app organization

Use domain-focused Django apps with one clear owner for each responsibility. A reasonable target structure is:

```text
backend/
  config/                 # settings, root URLs, ASGI/WSGI
  apps/
    accounts/             # custom user, authentication, roles
    profiles/             # candidate profiles, skills, education, resumes metadata
    companies/            # companies and recruiter memberships
    jobs/                  # jobs, job skill requirements, job search
    applications/          # applications and status history
    guidance/              # matching, skill gaps, career/AI requests and results
    administration/        # moderation and aggregate admin reporting, if needed
```

- Create only apps needed by the feature being implemented. The structure above is a guide, not a reason to create empty apps in advance.
- Keep the custom user model in `accounts` and define it before the first migration.
- Keep recruiter-company membership in the company domain; a user's global role alone does not grant access to every company.
- Keep provider-specific AI code behind the guidance integration boundary. Split it into another Django app only if a real independent lifecycle or ownership need appears.
- Within an app, use conventional modules (`models.py`, `serializers.py`, `views.py`, `urls.py`, `permissions.py`, `tests/`). Add a `services.py` or a small `services/` package when business operations need a clear home.
- Avoid circular imports and cross-app reach-through. Call a domain's public service/API rather than importing another app's private helper.

## 5. Django REST Framework conventions

- Expose JSON APIs beneath `/api/v1/`; keep URL naming and resource names consistent with `docs/API_DESIGN.md`.
- Use serializers for input validation and output representation. Do not return Django model objects or unrestricted model fields directly.
- Use DRF authentication and permission classes. Every private endpoint must check both the user's role and object/company ownership where applicable.
- Scope querysets to the current user or authorized company before retrieving private objects. Do not rely only on a later UI check or a serializer write restriction.
- Use pagination for collection endpoints and allowlist filter/order fields. Bound page size and expensive searches.
- Keep views thin and delegate multi-step business rules to focused domain services.
- Use explicit HTTP methods and status codes. Use `201` for creation, `202` for accepted asynchronous work, `204` for successful no-content operations, `409` for conflicts, and appropriate `4xx` codes for client errors.
- Document endpoints and keep the API schema aligned with actual request/response behavior.

## 6. React component organization

A simple feature-oriented frontend layout is preferred:

```text
frontend/src/
  app/                    # app bootstrap, routes, providers
  components/             # small shared UI components
  features/
    auth/
    profile/
    companies/
    jobs/
    applications/
    guidance/
    admin/
  services/               # API client and shared integrations
  hooks/                  # reusable React hooks, when needed
  styles/                 # Tailwind entry point and small global rules
```

- Keep feature-specific UI, forms, and hooks near their feature. Put a component in shared `components/` only when it is genuinely reused or is a generic UI primitive.
- Prefer small functional components with clear props. Keep API calls and state transitions out of large presentation components when a feature hook/service makes the flow easier to follow.
- Use the existing router and state approach. Do not add a global state library for local/simple state.
- Keep API access in a shared client/service layer so authentication, base URL, and error handling are consistent.
- Provide clear loading, empty, success, and failure states. Use semantic HTML and accessible labels, keyboard behavior, and focus states.
- Do not duplicate backend authorization or business rules in the client; client checks improve UX but never establish security.

## 7. Tailwind CSS conventions

- Use the project's Tailwind configuration and utility classes as the primary styling approach.
- Follow consistent spacing, typography, color, and responsive breakpoint patterns already established in the UI.
- Use mobile-first responsive utilities and accessible focus/disabled states.
- Extract a shared component when a repeated visual pattern has meaningful behavior or variants. Avoid premature componentization of one-off markup.
- Avoid large repeated class strings where a small reusable component or a clearly named variant would improve readability.
- Do not add a second styling framework or broad custom CSS layer without discussing the need.
- Ensure text contrast and controls remain usable with keyboard navigation; do not communicate state through color alone.

## 8. SQLite and data conventions

- SQLite is the primary database. Use Django's ORM, migrations, model constraints, and transactions; do not access SQLite from the frontend.
- Do not commit the database file, journal/WAL files, backups, or private uploads. Keep them out of static/public paths and protect them with filesystem permissions.
- Use migrations for schema changes and test migrations from a clean database when schema behavior changes.
- Normalize values used for uniqueness (such as email and skill names) consistently at the application boundary; enforce uniqueness in the database where possible.
- Add indexes to support measured/common queries, not speculatively to every field.
- Keep write transactions short and avoid assumptions of high parallel write throughput. Define and verify a safe backup/restore process for deployment.
- Store resume bytes in private file storage; persist metadata and a storage key in SQLite.
- Keep models portable through Django's ORM where practical. Any database-specific SQL, pragma, locking, or migration decision must be explained and tested.
- Discuss any proposed move from SQLite to a server database before changing settings, dependencies, or deployment architecture.

## 9. API response and error handling

- Follow the common response and error contract in `docs/API_DESIGN.md`.
- Return predictable JSON for success and errors. Validation errors should identify fields without exposing internal implementation details.
- Use appropriate HTTP status codes; do not return `200` for failed operations or `500` for normal validation/permission conflicts.
- Never expose stack traces, SQL details, provider response secrets, filesystem paths, tokens, or passwords to clients.
- On the frontend, centralize API error parsing and show a concise, actionable message. Preserve field-level validation feedback when available.
- Treat AI provider failures as a safe, bounded error; core profile, job, and application flows must remain usable.

## 10. Authentication and authorization

- Use JWT only through the backend's configured authentication flow. Keep access credentials short-lived and refresh credentials revocable; do not invent a parallel token scheme.
- Choose and document browser storage deliberately. If cookies are used, apply secure, HttpOnly, SameSite, and CSRF protections as appropriate. Never put long-lived credentials in URLs or logs.
- Hash passwords with Django's password handling; never implement custom password hashing.
- Require authentication for private data and enforce role plus ownership/membership on the backend for every operation.
- Candidates may access only their own private profile, resumes, applications, and AI results.
- Recruiters may access only companies/jobs/applications within active memberships and their membership permission level.
- Admin access is explicit, limited to administrative endpoints, and audited for sensitive actions. Do not grant admin visibility into private resume contents by default.
- Return `401` for unauthenticated requests and `403` for authenticated but unauthorized requests, or use a documented `404` concealment policy consistently.

## 11. Security requirements

- Never hardcode or commit API keys, passwords, signing keys, database secrets, or production credentials. Read secrets from environment configuration or a secrets manager; provide only safe examples in templates.
- Keep AI provider credentials on the backend. Minimize data sent to the provider and validate structured responses before returning or storing them.
- Use HTTPS in deployment, restrictive CORS, secure cookie settings if applicable, CSRF protection when applicable, and rate limits on login, reset, uploads, applications, and AI endpoints.
- Validate all input on the server. Treat uploaded files as untrusted: enforce size/type limits, inspect content where possible, use generated storage names, and keep files private.
- Prevent mass assignment by explicitly allowing writable serializer fields. Avoid leaking private fields in serializers or list endpoints.
- Do not log passwords, authorization headers, access/refresh tokens, reset links, raw resumes, or full AI prompts.
- Protect SQLite files, backups, and uploaded files from public web access. Use least-privilege filesystem and service permissions.
- Follow privacy minimization and document consent, retention, deletion, and backup protection before production use.

## 12. Testing requirements

- Add meaningful tests for each implemented feature. Prioritize domain rules, serializer validation, authentication, object-level permissions, and API behavior.
- Test both allowed and denied paths, including cross-user and cross-company access attempts.
- Use Django's test framework and the project's established React test tooling. Do not add a test framework or dependency without a demonstrated need.
- Isolate external AI calls behind an adapter and use a fake/mock provider in tests; tests must not require real API credentials or incur provider charges.
- Test SQLite behavior using the configured test database; use temporary files or Django's test database mechanisms rather than modifying a developer's data.
- After every major implementation, run the relevant backend/frontend tests and report the commands and outcomes. Run broader checks when a change crosses app boundaries.
- Never claim tests passed unless they were actually run; clearly report skipped tests and environmental blockers.

## 13. Git and commit conventions

- Use focused commits with imperative subject lines and the Conventional Commits format where practical: `feat: add candidate profile API`, `fix: restrict recruiter application access`, `docs: clarify SQLite backup guidance`, `test: cover job ownership permissions`.
- Keep unrelated changes out of a commit. Review `git diff` and status before committing.
- Do not commit secrets, local SQLite databases, uploads, build output, virtual environments, or generated files unless the project explicitly requires a tracked artifact.
- Do not rewrite shared history, force-push, or discard user changes without explicit instruction.
- Commit messages should explain the user-visible purpose, not implementation trivia.

## 14. Documentation and implementation decisions

- Keep `docs/` aligned with implemented behavior when requirements or architecture change, but discuss architecture changes first.
- Explain non-obvious choices in concise comments or docs; comments should explain why, not restate what the code says.
- Keep the solution simple enough to explain: describe the request flow, permission check, data change, and any external service in plain language.
- Do not implement application features when the active task is documentation-only.
