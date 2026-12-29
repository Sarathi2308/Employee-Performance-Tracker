# ProFeed Project Feedback API

FastAPI backend for project delivery tracking and evidence-based employee feedback.
It follows the existing Beacon/FastAPI layout and supports one role per user:
`ADMIN`, `MANAGER`, `PROJECT_MANAGER`, or `EMPLOYEE`.

## Requirements

- Python 3.11+
- MySQL 8.4 (or Docker Desktop to run the included database service)

## Local setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set unique local values for `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`,
`JWT_SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in `.env` before starting
the database:

```powershell
docker compose up -d mysql
uvicorn app.main:app --reload
```

On startup, the API creates any missing tables in the configured MySQL database.
The database itself must already exist. To create the initial administrator,
run `python -m app.bootstrap_admin` in a second terminal after the API has
started. Alternatively, `python -m app.bootstrap_db` creates the tables without
starting the API. Neither method alters existing tables.

The API is available at `http://127.0.0.1:8000`; OpenAPI documentation is at
`http://127.0.0.1:8000/docs`. The health check is `GET /api/v1/health`.
JSON responses use a shared envelope: `{ "status": "1", "message": "...", "data": ... }`
on success and `{ "status": "-1", "message": "...", "data": ... }` on errors.
List endpoints return their list in `data` without a separate `total_count`.
CSV exports and `204 No Content` endpoints retain their raw response format.
Request fields accept snake_case or camelCase; model responses use camelCase.
The development CORS defaults permit a frontend on `localhost:5173`; configure
`CORS_ORIGINS` for the actual frontend URL(s).
Admin bootstrap creates the first administrator; administrators can create and
manage subsequent accounts. Passwords are Argon2-hashed. Access tokens expire
after 30 minutes and refresh tokens after 7 days by default. Refresh is one-time and rotates the stored refresh-token hash. A user has one
active login session; logging in again, logging out, changing the password, or
deactivating the account invalidates that user's previous tokens.

The MySQL connection is configured from `MYSQL_*` environment variables. Database
sessions are created only when the `get_db` dependency is used. Do not commit the
local `.env` file.

## API routes

All routes are prefixed with `/api/v1`. Except health, login, refresh, and initial
administrator setup, endpoints require `Authorization: Bearer <access_token>`.

- **Authentication:** `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`,
  `GET /auth/me`, `POST /users/me/password`
- **People:** `GET/POST /users`, `GET/PUT /users/{user_id}`, and
  `POST /users/first-admin`. The first-admin route is public, only works while
  the user table is empty, and always creates an `ADMIN`; later user creation,
  role changes, and deactivation are administrator-only. Roles: `ADMIN`,
  `MANAGER`, `PROJECT_MANAGER`, `EMPLOYEE`. The shared `RoleID` enum assigns
  IDs 1–4 in that order; API and database role values remain the role names.
- **Projects:** `GET/POST /projects`, `GET/PUT /projects/{project_id}`,
  `GET/POST /projects/{project_id}/members`,
  `DELETE /projects/{project_id}/members/{employee_id}`
- **Feedback:** `GET/POST /reviews`, `GET/PUT /reviews/{review_id}`,
  `POST /reviews/{review_id}/submit`, `/response`, `/discussion`,
  `/hr-validation` (administrator), `/acknowledge`, `/finalize`, and
  `/growth-actions`
- **Periods:** `GET/POST /reviews/periods` (creation is administrator-only)
- **Goals:** `GET/POST /goals`, `PUT /goals/{goal_id}`,
  `POST /goals/{goal_id}/approve`, `/request-changes`, `/evaluate`
- **Settings:** `GET /settings`, `PUT /settings/workflow`,
  `POST /users/me/password`
- **Dashboard and analytics:** `GET /reports/overview`,
  `GET /reports/performance`, `GET /reports/people-risk`,
  `GET /reports/performance.csv`, `GET /reports/audit-log.csv`
- **Notifications:** `GET /notifications`, `POST /notifications/{id}/read`,
  `POST /notifications/read-all`
- **Health:** `GET /health`

Feedback uses four 1–5 competencies: `DELIVERY`, `PROBLEM_SOLVING`,
`COLLABORATION`, and `IMPACT`. A review must include evidence reviewed and
specific work examples before submission. The review flow is draft, employee
response, recorded discussion, acknowledgement, then finalization.

Protected endpoints require `Authorization: Bearer <access_token>`. Review ratings
use `DELIVERY`, `PROBLEM_SOLVING`, `COLLABORATION`, and `IMPACT`, each scored 1–5.
The overall score is calculated by the API when the review is submitted.

Before upgrading an existing Beacon database, back it up and apply
[`migrations/001_profeed_workflow.sql`](./migrations/001_profeed_workflow.sql)
once; it converts the former roles array to one  and adds the ProFeed fields.
