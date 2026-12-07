# Backoffice Dashboard

A bilingual (English / 日本語) back-office dashboard for a small Japanese company:

**[Live demo](https://backoffice-frontend-s7bl.onrender.com/)**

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
  makes local setup dependency-free. SQLAlchemy keeps one code path for both.
- **Render** — one Blueprint deploys the Dockerised API and the static frontend with
  health checks and secret environment variables.

## Stack

| Layer    | Technology                                        |
| -------- | ------------------------------------------------- |
| API      | FastAPI, SQLAlchemy 2, Pydantic 2                 |
| Database | PostgreSQL (Neon) in production, SQLite locally   |
| Frontend | Vue 3 + TypeScript, Vite, D3, vue-i18n            |
| Deploy   | Render Blueprint (`render.yaml`), Docker + static |


## Run it locally

Requirements: Python 3.11+ and Node.js 18+.

### 1. API

```powershell
cd server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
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

## Environment variables

| Variable       | Where           | Purpose                                                          |
| -------------- | --------------- | ---------------------------------------------------------------- |
| `DATABASE_URL` | API             | SQLAlchemy URL. Postgres/Neon in production, SQLite for local dev |
| `CLIENT_URL`   | API             | Comma-separated browser origins allowed by CORS                  |
| `VITE_API_URL` | frontend build  | Absolute URL of the API (no trailing slash)                      |

---

## Notes and limitations

- The payroll calculator is an **illustrative approximation**, not a statutory
  calculation. Contribution rates and the withholding schedule must be replaced
  with the official 2026 tables before any real payroll use.
- Expense approval and expense submission are unauthenticated demo endpoints.
- Money flow uses approved expenses only; employer social insurance is shown as
  a separate outflow funded by client payments so every node balances.
