# CareerMate AI frontend

The frontend uses React 19, Vite, Tailwind CSS, React Router, Axios, React Hook Form, and Recharts. The first implementation includes public pages, authentication, the student workspace, recruiter job workflows, and role-aware administration routes.

## Run locally

1. Create `frontend/.env` from `.env.example` and set `VITE_API_BASE_URL` to the Django API root (for example, `http://127.0.0.1:8000/api/v1`).
2. From this directory, run `npm install` once, then `npm run dev`.
3. Start Django separately and open the local Vite address printed in the terminal.

Run `npm run build` to produce the production bundle in `dist/`.

## Authentication and data

The short-lived access token stays in memory. The rotating refresh token is held in `sessionStorage` so a page refresh in the same browser tab can restore the session; logout asks Django to revoke it. The current API returns JWTs as JSON, so the browser must hold the refresh token for this flow. API calls use `VITE_API_BASE_URL`, and role checks only control navigation; Django remains responsible for authorization.

Student and recruiter pages use the existing REST endpoints. The current backend does not expose administrator user, company moderation, job moderation, or analytics endpoints. The admin pages therefore explain this gap and do not display sample records or call invented APIs.
