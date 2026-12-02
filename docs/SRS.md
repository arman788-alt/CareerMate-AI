# Software Requirements Specification (SRS)

## 1. Introduction

### 1.1 Purpose

This document specifies CareerMate AI, a career guidance and job recommendation web platform. It is the planning baseline for implementation and review, including a plain-language architecture explanation for a university viva.

### 1.2 Scope

The system has three user roles: student/job seeker, company/recruiter, and administrator. Candidates manage career data, explore jobs, and request guidance. Recruiters manage organizations, jobs, and applications. Administrators manage operations and review aggregate activity. The stack is React, Tailwind CSS, Django, Django REST Framework, SQLite, JWT, and a modular external AI integration.

### 1.3 Terms

- **Candidate:** student or job seeker account.
- **Recruiter:** user authorized to act for a company through membership.
- **Job match:** relevance estimate based on profile and job criteria, not a hiring probability.
- **RBAC:** role-based access control, supplemented with record ownership checks.

### 1.4 Assumptions and constraints

- SQLite is the primary database for the planned application and is accessed only through Django's ORM.
- Browser-to-backend communication uses HTTPS and JSON REST APIs in deployment.
- The backend is authoritative for validation, permissions, and state transitions.
- External AI availability, latency, cost, and data policies can change; core workflows must work without it.
- Resume bytes are stored in private file storage, not SQLite. SQLite stores metadata and an opaque file key.
- Privacy and employment requirements must be reviewed for the deployment jurisdiction before launch.
- SQLite is appropriate for development and modest single-instance usage. Expected write concurrency, backup procedure, and deployment topology must be checked before production; higher concurrency or multiple API instances may call for a server database.

## 2. Overall description

### 2.1 Product perspective

This is a browser client and API server. React renders the UI and calls Django REST endpoints. Django applies domain rules and uses the ORM to persist records in SQLite. A backend AI adapter calls a configured external provider only when requested. Private resume storage is a separate concern. If AI processing becomes too slow, it can later be moved behind a background worker without changing the provider boundary.

### 2.2 User classes

1. **Candidate:** manages their own profile, skills, education, resumes, applications, and guidance requests.
2. **Recruiter:** manages company and job resources only for companies where they have an active membership.
3. **Administrator:** moderates accounts and platform content and views aggregate analytics.

### 2.3 Operating environment

Modern desktop/mobile browsers; React single-page application; Python/Django REST API; SQLite database file on a protected application host; external AI provider accessed only by the backend; private file storage for resume uploads.

## 3. Functional requirements

Priority **Must** means required for initial usable release; **Should** means near-term; **Could** means later enhancement.

### 3.1 Authentication and authorization

- **FR-AUTH-01 (Must):** Visitors can register as candidates or recruiters using validated email and password.
- **FR-AUTH-02 (Must):** Users can log in and obtain short-lived JWT access credentials through a secure flow.
- **FR-AUTH-03 (Must):** Users can refresh and revoke sessions and request password reset without disclosing whether an email is registered.
- **FR-AUTH-04 (Must):** The API checks role and record ownership for every protected operation; UI hiding is not authorization.
- **FR-AUTH-05 (Should):** Administrators can deactivate accounts and review role assignments.
- **FR-AUTH-06 (Should):** Email verification can be required by deployment policy.

### 3.2 Candidate profile, skills, education, resume

- **FR-PROF-01 (Must):** Candidates can create/read/update their own profile with headline, summary, location, experience level, and preferences.
- **FR-PROF-02 (Must):** Candidates can manage their own skills with proficiency and optional years of experience.
- **FR-PROF-03 (Must):** Candidates can manage education entries with institution, qualification, field, dates, and description.
- **FR-PROF-04 (Should):** Candidates can manage work experience and portfolio links.
- **FR-PROF-05 (Should):** Candidates can upload, list, select, and delete their own resume under file type and size limits.
- **FR-PROF-06 (Must):** Users cannot modify another candidate's private profile data.

### 3.3 Companies and jobs

- **FR-JOB-01 (Must):** Recruiters can create/update companies where authorized.
- **FR-JOB-02 (Must):** Authorized recruiters can create, edit, publish, close, and archive company jobs.
- **FR-JOB-03 (Must):** A job records title, description, location/work mode, employment type, experience level, skills, status, and closing date.
- **FR-JOB-04 (Must):** Users can browse/filter published open jobs by keyword, location, work mode, type, and skills.
- **FR-JOB-05 (Must):** Recruiters can access only jobs and applications belonging to their authorized companies.
- **FR-JOB-06 (Should):** Administrators can moderate reported or policy-violating content.

### 3.4 Applications

- **FR-APP-01 (Must):** A candidate can apply to an open job with a selected resume and optional cover letter.
- **FR-APP-02 (Must):** Candidates can view their own applications and statuses.
- **FR-APP-03 (Must):** Authorized recruiters can review applications and update status through allowed transitions.
- **FR-APP-04 (Must):** The system prevents duplicate applications from a candidate to the same job.
- **FR-APP-05 (Should):** Status changes are timestamped and candidate-visible where appropriate.

### 3.5 Recommendations and matching

- **FR-REC-01 (Must):** The system ranks open jobs for a candidate using a documented baseline such as skill overlap and optional preferences.
- **FR-REC-02 (Must):** Match results expose matched/missing skills and explain the relevance score; they do not claim to predict hiring.
- **FR-REC-03 (Should):** Candidates can request career suggestions based on profile and interests.
- **FR-REC-04 (Should):** Candidates can inspect skill gaps for a job or target role.
- **FR-REC-05 (Should):** Recommendations can be refreshed after relevant profile changes or explicit request.

### 3.6 AI resume analysis and roadmap

- **FR-AI-01 (Should):** On explicit request, the system analyzes a selected resume and returns structured feedback on clarity, evidence, skills, and role alignment.
- **FR-AI-02 (Should):** Candidates can request a learning plan for a target role/job based on current and target skills.
- **FR-AI-03 (Should):** AI output is labeled as advisory, assumptions are clear, and users can review it before use.
- **FR-AI-04 (Must):** Timeouts, provider failures, malformed outputs, and rate limits produce safe errors without corrupting user data.
- **FR-AI-05 (Must):** Provider credentials are configured outside source code and never sent to the browser.
- **FR-AI-06 (Should):** Requests minimize personal data, avoid logging raw resume/prompt content, and require explicit per-request consent before profile or resume content is sent to an external provider. Resume-based results are not cached or persisted.

### 3.7 Administration and analytics

- **FR-ADM-01 (Should):** Admins can search, review, and deactivate accounts with audited access.
- **FR-ADM-02 (Should):** Admins can review companies/jobs and apply moderation actions.
- **FR-ADM-03 (Should):** Admins can view aggregate counts/trends without unnecessary resume access.
- **FR-ADM-04 (Must):** Privileged actions are restricted and recorded in an audit trail.

### 3.8 API

- **FR-API-01 (Must):** The API validates inputs and returns consistent JSON errors and HTTP status codes.
- **FR-API-02 (Must):** Lists are paginated and filtering/sorting is bounded and allowlisted.
- **FR-API-03 (Must):** The API is versioned and documented; breaking changes are controlled.

## 4. Non-functional requirements

- **NFR-SEC-01:** Production uses HTTPS. Passwords are stored only as Django password hashes. JWT lifetime is bounded; refresh credentials are revocable and handled with secure browser storage appropriate to the chosen flow.
- **NFR-SEC-02:** Apply least privilege, server-side validation, CSRF protection for cookie credentials, CORS allowlisting, sensitive-endpoint rate limits, and safe upload checks.
- **NFR-SEC-03:** Secrets are not committed. Protect the SQLite file and its backups with host filesystem permissions; never expose it through static/media hosting or source control.
- **NFR-PRIV-01:** Minimize collected data and define consent, retention, export, and deletion behavior before production.
- **NFR-PRIV-02:** Resume files are private, access-controlled, and served through authorized short-lived access where suitable.
- **NFR-PERF-01:** Set a target p95 below 500 ms for ordinary API calls under the agreed single-instance load, excluding external AI calls; paginate and index query patterns.
- **NFR-PERF-02:** Bound AI payload size, timeouts, and quotas; move slow operations to background processing if measured needs justify it.
- **NFR-REL-01:** AI provider outage must not block profiles, job browsing, or applications.
- **NFR-REL-02:** Define SQLite backup and restore procedures and verify restoration before production release.
- **NFR-SCALE-01:** Keep frontend and API independently deployable. Monitor SQLite write contention and deployment constraints; plan migration to a server database if concurrency or multi-instance needs outgrow SQLite.
- **NFR-MAINT-01:** Separate API, domain services, persistence, and provider-specific AI code.
- **NFR-MAINT-02:** Meaningful tests cover business behavior, validation, authentication, and access boundaries.
- **NFR-UX-01:** Responsive UI with clear loading, empty, success, and error states.
- **NFR-ACCESS-01:** Follow WCAG 2.1 AA practices for semantic structure, keyboard use, focus, contrast, and labels.
- **NFR-OBS-01:** Logs use request correlation and safe diagnostics; exclude tokens, passwords, raw resumes, and full AI prompts.

## 5. External interfaces

- **UI:** React + Tailwind over HTTPS.
- **Backend:** JSON REST API under `/api/v1/`, authenticated with JWT.
- **Database:** Django ORM backed by SQLite; database file accessible only to backend process.
- **AI:** Backend-only HTTPS through a provider adapter with structured request/response contract.
- **Files:** Validated resume upload/download through private storage.

## 6. Business rules

1. Initial design gives each user one global role; recruiter access to companies is represented by memberships.
2. Candidates own their profile, skills, education, resume metadata, and applications.
3. Recruiters can act only for companies where membership is active and sufficient.
4. Only published, open, unexpired jobs accept applications.
5. A candidate may have at most one application per job; state transitions are validated.
6. AI output is advisory and user-reviewed; match scores are not hiring probabilities.

## 7. Initial release acceptance criteria

- Candidate can register, complete a profile, browse jobs, see a match explanation, apply, and track status.
- Recruiter can create a company/job and review applications without accessing another company's private data.
- Admin actions are permission-gated and audited.
- Private data and resumes are inaccessible without authorization.
- Core workflows continue when AI is unavailable; SQLite backup/restore has been rehearsed for deployment.

## 8. Decisions to confirm

Confirm the expected deployment/load and SQLite suitability, jurisdiction/privacy requirements, AI provider and data policy, resume storage, production email delivery, refresh-token approach, account role model, retention, and exact matching formula. Local password-reset emails use a private gitignored outbox; a real provider must still be selected and configured for deployment. If production requires multiple API instances or high concurrent writes, evaluate a server database before launch.
