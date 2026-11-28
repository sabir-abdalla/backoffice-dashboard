# Backoffice Dashboard

A bilingual (English / 日本語) back-office dashboard for a small Japanese company:

- payroll cost by department (stacked bars)
- headcount and turnover by fiscal month (dual-axis line chart)
- nationality distribution (donut)
- money flow from client payments to payroll, tax, social insurance and expenses (Sankey)
- expense submission activity (calendar heatmap)
- payroll calculator (employee and employer social insurance, withholding tax)
- expense approval queue

Fiscal years run **1 April – 31 March**.

## What it does and why these tools

The dashboard puts payroll cost, headcount and turnover, nationality mix, money flow
and expense activity on one screen, adds a payroll calculator and an expense approval
queue, and switches between English and Japanese. A FastAPI service owns the data and
calculations; a Vue single-page app renders the charts.

- **TypeScript + Vue 3** — typed props and reactive state keep a filter-driven
  dashboard predictable, and D3 draws the custom charts (stacked bars, Sankey,
  calendar heatmap) that generic chart libraries handle badly.
- **Python + FastAPI** — Python keeps the payroll arithmetic readable, Pydantic
  validates every request at the boundary, and FastAPI generates OpenAPI docs.
- **PostgreSQL (Neon) in production, SQLite locally and in tests** — the data is
  relational (employees → payroll runs, expenses) and benefits from real constraints
  and indexes. Postgres gives concurrency and managed backups in production; SQLite
  makes local setup and the test suite dependency-free. SQLAlchemy keeps one code
  path for both.
- **Render** — one Blueprint deploys the Dockerised API and the static frontend with
  health checks and secret environment variables.

## Stack

| Layer    | Technology                                        |
| -------- | ------------------------------------------------- |
| API      | FastAPI, SQLAlchemy 2, Pydantic 2                 |
| Database | PostgreSQL (Neon) in production, SQLite locally   |
| Frontend | Vue 3 + TypeScript, Vite, D3, vue-i18n            |
| Deploy   | Render Blueprint (`render.yaml`), Docker + static |

## Repository layout

```
server/
  app/
    main.py            FastAPI app, CORS, /health, lifespan seeding
    database.py        engine/session; DATABASE_URL handling
    models.py          SQLAlchemy models and constraints
    schemas.py         Pydantic request/response models + validation
    fiscal.py          April–March fiscal-year helpers
    routers/           departments, payroll, flows, expenses
    services/          payroll_calculator.py, seed.py
  scripts/reset_db.py  drop + recreate + seed
  tests/               pytest suite (SQLite, isolated)
client/
  src/
    App.vue            dashboard shell, filters, data loading
    components/        charts + payroll/expense tools
    composables/       useApi, useD3Chart
    lib/               formatting and chart helpers
    i18n/              en.json, ja.json
  vite.config.ts
render.yaml            Render Blueprint (API + static site)
```

---

## Run it locally

Requirements: Python 3.11+ and Node.js 18+.

### 1. API

```powershell
cd server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# edit .env and set DATABASE_URL
```

`DATABASE_URL` options:

- **Neon/Postgres** — copy the pooled connection string, e.g.
  `postgresql://user:password@ep-xxxx-pooler.region.aws.neon.tech/db?sslmode=require`
- **SQLite, no database server needed** — `sqlite:///./dev.db`

Then create the schema and demo data, and start the API:

```powershell
.\.venv\Scripts\python.exe scripts\reset_db.py --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Interactive docs: <http://localhost:8000/docs>
- Health probe: <http://localhost:8000/health>

> `reset_db.py --yes` **drops every table** in the configured database and
> recreates the demo data. Run it once after cloning, and again whenever the
> schema changes. Use `--no-seed` to recreate an empty schema.

To run against SQLite without editing `.env`, set the variable for the session
(real environment variables win over `.env`):

```powershell
$env:DATABASE_URL = "sqlite:///./dev.db"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

The database is seeded automatically on startup when it is empty, so a fresh
SQLite database needs no extra step.

### 2. Frontend

```powershell
cd client
npm install
npm run dev
```

Open <http://localhost:5173>. In development the client calls
`http://localhost:8000` by default; create `client/.env` with
`VITE_API_URL=http://localhost:8000` to point it somewhere else.

### 3. Tests and type checks

```powershell
cd server
.\.venv\Scripts\python.exe -m pytest

cd ..\client
npm run build        # runs vue-tsc, then the production build
```

The test suite forces a temporary SQLite database, so it never touches the
database in `server/.env`.

---

## Environment variables

| Variable       | Where           | Purpose                                                          |
| -------------- | --------------- | ---------------------------------------------------------------- |
| `DATABASE_URL` | API             | SQLAlchemy URL. Postgres/Neon in production, SQLite for local dev |
| `CLIENT_URL`   | API             | Comma-separated browser origins allowed by CORS                  |
| `VITE_API_URL` | frontend build  | Absolute URL of the API (no trailing slash)                      |

---

## Deploy to Render

1. Push this repository to GitHub.
2. In Render: **New → Blueprint**, select the repository. Render reads
   `render.yaml` and creates:
   - `backoffice-api` — Docker service, health check `/health`
   - `backoffice-frontend` — static site built with `npm ci && npm run build`
3. Set the environment variables (they are marked `sync: false`):

   | Service               | Variable       | Value                                              |
   | --------------------- | -------------- | -------------------------------------------------- |
   | `backoffice-api`      | `DATABASE_URL` | Neon pooled connection string with `sslmode=require` |
   | `backoffice-api`      | `CLIENT_URL`   | `https://backoffice-frontend.onrender.com` (your URL) |
   | `backoffice-frontend` | `VITE_API_URL` | `https://backoffice-api.onrender.com` (your URL)     |

4. Deploy the API first so its URL exists, then set `CLIENT_URL` and redeploy
   the API, then set `VITE_API_URL` and redeploy the frontend.

`VITE_API_URL` is baked in at build time: changing it requires a rebuild of the
static site, not just a restart.

The first API start creates the schema and seeds the demo data. To refresh the
demo data later, run `python scripts/reset_db.py --yes` against the production
`DATABASE_URL` from your machine or the Render shell.

---

## Notes and limitations

- The payroll calculator is an **illustrative approximation**, not a statutory
  calculation. Contribution rates and the withholding schedule must be replaced
  with the official 2026 tables before any real payroll use.
- There is **no authentication**. Do not put real employee or expense data
  behind a public URL without adding auth first.
- Expense approval and expense submission are unauthenticated demo endpoints.
- Money flow uses approved expenses only; employer social insurance is shown as
  a separate outflow funded by client payments so every node balances.
