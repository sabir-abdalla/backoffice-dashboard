# Backoffice Dashboard

A bilingual (English / 日本語) back-office dashboard for a small Japanese company:
payroll cost, headcount, nationality mix, money flow and expense activity on one
screen, plus a payroll calculator and an expense approval queue.

**Live demo:** https://backoffice-frontend-s7bl.onrender.com/

![The dashboard](screenshots/01-dashboard.jpg)

## What it shows

- **Payroll cost by department** — stacked bars splitting base salary, overtime,
  bonus and social insurance for Engineering, Finance, HR & Admin, Operations and
  Sales.
- **Headcount and turnover** — a dual-axis line chart by fiscal month.
- **Nationality distribution** — a donut over the 120 employees.
- **Money flow** — a Sankey from client payments through payroll and expenses.
- **Expense submission activity** — a calendar heatmap of the last months.
- **Payroll calculator** and an **expense approval queue**.

Two filters drive everything: fiscal year and department. Fiscal years run
**1 April – 31 March**, so the `2026` filter covers April 2026 to March 2027.

## How the dashboard works

### Money flow

![Money flow](screenshots/02-money-flow.jpg)

Client payments enter on the left and split into payroll and operating expenses.
Payroll then divides into withholding tax, social insurance and net pay, so every
node balances: the width of a link is the yen amount behind it. Employer social
insurance is drawn as a separate outflow funded by client payments. The diagram is
recomputed whenever the fiscal-year or department filter changes, and only
**approved** expenses are counted.

### Payroll calculator and expense approval

![Payroll calculator and expense queue](screenshots/03-payroll-calculator.jpg)

Enter a base salary, overtime, bonus, age and number of dependents, then press
**Calculate pay**. The API returns gross pay, employee and employer social
insurance, withholding tax and net pay — for example ¥450,000 base + ¥30,000
overtime + ¥100,000 bonus gives ¥580,000 gross and ¥452,447 net for a 32-year-old
with two dependents.

Beside it, every pending expense can be approved or rejected. Approving one
updates the money-flow chart, because the Sankey only includes approved expenses.

### English and Japanese

![Japanese interface](screenshots/04-japanese.jpg)

The **日本語 / English** button switches the title, filters, chart axes, legends,
table headers and calculator labels through `vue-i18n`; no page reload, and the
formatted yen values stay JP¥.

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI, SQLAlchemy 2, Pydantic 2 |
| Database | PostgreSQL (Neon) in production, SQLite locally and in tests |
| Frontend | Vue 3 + TypeScript, Vite, D3, vue-i18n |
| Deploy | Render Blueprint (`render.yaml`), Docker API + static frontend |

**Why these tools:** TypeScript keeps the props and reactive state of a
filter-driven dashboard predictable, and D3 draws the charts that generic chart
libraries handle badly (stacked bars, a Sankey, a calendar heatmap). Python keeps
the payroll arithmetic readable, Pydantic validates every request at the boundary
and FastAPI publishes OpenAPI docs; SQLAlchemy provides one code path over both
PostgreSQL and SQLite.

## Run it locally

Requirements: Python 3.11+ and Node.js 18+.

### 1. API

```powershell
cd server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env      # set DATABASE_URL, or use sqlite:///./dev.db
.\.venv\Scripts\python.exe scripts\reset_db.py --yes   # schema + demo data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API on <http://localhost:8000>, interactive docs on <http://localhost:8000/docs>,
health probe on <http://localhost:8000/health>.

> `reset_db.py --yes` drops every table in the configured database and recreates
> the demo data. Use `--no-seed` to recreate an empty schema.

### 2. Frontend

```bash
cd client
npm install
npm run dev        # http://localhost:5173, calls the API on port 8000
```

In development the client falls back to `http://localhost:8000`; a production
build needs `VITE_API_URL` set to the deployed API's absolute URL.

## Notes and limitations

- The payroll calculator is an **illustrative approximation**, not a statutory
  calculation — contribution rates and the withholding schedule must be replaced
  with the official tables before any real payroll use.
- Expense approval and submission are unauthenticated demo endpoints.
- Money flow counts approved expenses only, and employer social insurance is shown
  as a separate outflow so that every node in the Sankey balances.
