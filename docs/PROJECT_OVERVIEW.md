# CareerMate AI — Project Overview

## Purpose and scope

CareerMate AI helps students and job seekers understand career options, discover relevant jobs, identify skill gaps, improve resumes, and plan learning. Recruiters manage company profiles, vacancies, and applications. Administrators oversee users, platform content, and aggregate activity.

This repository is at the planning stage. These documents describe the intended product; no application code is part of this task.

### Main users

| User | Main activities |
|---|---|
| Student / job seeker | Manage profile, skills, education, and resumes; browse and apply for jobs; request recommendations and guidance |
| Company / recruiter | Manage authorized company profiles and memberships; publish jobs; review applications |
| Administrator | Manage accounts and platform content; moderate reports; review aggregate analytics |

### Planned capabilities

Authentication and authorization; candidate profiles, skills, and education; company and job management; applications; explainable job matching; AI-assisted career recommendations, skill-gap analysis, resume feedback, and learning roadmaps; administrative analytics.

Out of scope for an initial release: payments, interview hosting, automatic hiring decisions, scraping third-party job boards, and job-placement guarantees.

## System architecture

```mermaid
flowchart LR
  Person[Candidate, recruiter, admin] --> UI[React + Tailwind web app]
  UI -->|HTTPS JSON + JWT| API[Django REST API]
  API --> Auth[Authentication and permissions]
  API --> Domain[Profiles, jobs, applications, guidance]
  Domain --> DB[(SQLite database)]
  Domain --> AI[Provider-independent AI adapter]
  AI --> Provider[External AI API]
```

React presents the interface. Django REST Framework validates requests, enforces business rules and permissions, and reads/writes data. SQLite is the primary relational database for this planned application. The AI adapter isolates vendor-specific calls so provider changes do not spread through the product. AI keys and other secrets come from environment configuration or a secrets manager, never source code.

SQLite is straightforward to install and maintain and is suitable for development, demonstrations, and modest single-instance deployments. Its write concurrency and multi-instance deployment constraints should be considered as usage grows. Django's ORM and migrations make a later move to a server database possible, but that transition still needs deliberate migration and operational planning; it is not automatic scalability.

## Design principles

- Keep business rules and authorization in Django, not only in the React interface.
- Check recruiter company membership and ownership on every private operation.
- Use versioned JSON REST endpoints and consistent validation/errors.
- Keep resumes private and minimize personal data sent to AI services.
- Explain matching factors; a match score is relevance guidance, not a hiring probability.
- Make AI optional, modular, schema-validated, rate-limited, and resilient to provider failures.
- Add meaningful tests for business rules and permission boundaries during implementation.

## Suggested first release

Start with accounts, profiles, companies/jobs, applications, and a transparent baseline job-matching formula. Add AI-assisted resume analysis and roadmaps once the core workflow is stable.

See [SRS](SRS.md), [database design](DATABASE_DESIGN.md), [API design](API_DESIGN.md), and [roadmap](DEVELOPMENT_ROADMAP.md).
