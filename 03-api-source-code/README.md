# Personal Finance Tracker API with OOP and SQL

Python 3.12, FastAPI and SQLite implementation of the supplied capstone outline.
Run commands from this directory. No default users or embedded credentials are shipped.

## Start locally

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn finance.api:app --host 127.0.0.1 --port 8000
```

Linux/macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn finance.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for Swagger UI or `/redoc` for reference docs.
Health is `/health`; the current specification is `/openapi.json`.
In a second terminal, run `python scripts/smoke_demo.py http://127.0.0.1:8000`
using the virtual environment's Python to demonstrate registration, authentication,
CRUD, filters and reporting. The script uses the standard library only.

## Start with Docker

```sh
docker compose up --build -d
docker compose ps
docker compose logs api
```

Compose binds to localhost and retains the database in a named volume.
See [deployment instructions](docs/DEPLOYMENT.md) for public hosting and verification.

## Behavior

- Abstract immutable `Transaction` with `Income` and `Expense` subclasses.
- One-pass ledger reports use lists/dictionaries and integer cents; no float arithmetic.
- Register/login/logout, one-hour bearer sessions, salted scrypt password hashes,
  token hashes in SQL, and user isolation on every private resource.
- Create/list/delete categories; transaction create/read/replace/delete;
  date/category/type filters, bounded pagination, and per-category summaries.
- SQL foreign keys prevent cross-user category references; checks reject invalid
  money, dates and kinds. Referenced categories cannot be deleted.
- One currency label per account (default INR), with two decimal minor units.
  No exchange-rate conversion, banking integration or recurring budgets are included.
- Date range ends are inclusive. For a monthly report, pass the first and last
  calendar date of that month. PUT replaces the full transaction.

Send money as JSON strings, e.g. `"125.50"`. Zero, negative, nonfinite, oversized
or sub-cent amounts return 422. Duplicate names and invalid category references
return 409; missing or other users' transaction IDs return 404. Deletes return 204.
Report balances may be negative. Do not mix currencies within an account.

## Verify and prepare uploads

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/package_deliverables.py
```

Packaging runs the tests, generates test evidence and OpenAPI from the application,
and creates the four file deliverables in `uploads/`. It excludes databases, virtual
environments, credentials and Git internals. See [submission guide](UPLOAD_GUIDE.md)
for exact filenames and destinations, and [criterion mapping](docs/EVALUATION_MAP.md)
for evidence against the 100-point rubric. Test evidence describes executed checks;
it does not assert that a public deployment or a Git remote exists.

## Source layout

```text
finance/domain.py        OOP entities and one-pass aggregation
finance/database.py      connections and parameterized SQL repository
finance/schema.sql       version 1 schema and indexes
finance/security.py      password and session services
finance/api.py           REST controllers, validation and OpenAPI models
tests/test_finance.py    domain, API, persistence, isolation and SQL tests
scripts/                reproducible packaging and live demo
docs/                   database design, deployment and evaluation evidence
.github/workflows/      tests and upload artifacts on push/pull request
```

The SQLite file defaults to `data/finance.db`, configurable with `DATABASE_PATH`.
Initialization creates missing tables, not upgrades to an existing schema. Future
schema changes need versioned migrations and a backup before deployment.

Framework reference: [FastAPI container deployment](https://fastapi.tiangolo.com/deployment/docker/).
