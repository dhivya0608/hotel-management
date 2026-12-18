<<<<<<< HEAD
# StayDesk: Hotel Management & Data Engineering System

Full-stack hotel operations app with an ETL pipeline and a star-schema warehouse for Power BI.

## Stack
- **Frontend:** React 18, TypeScript, Vite, React Router
- **Backend:** FastAPI, SQLAlchemy 2, JWT auth (admin / staff roles)
- **Database:** PostgreSQL 16
- **Data engineering:** Python, pandas, PostgreSQL warehouse, Power BI
- **Deployment:** Docker Compose, or Render + Neon

## Architecture
```
React ──REST/JWT──> FastAPI ──> PostgreSQL (public)
                                     │ extract
                                     ▼
                              pandas clean + transform
                                     │ load
                                     ▼
                          PostgreSQL (warehouse) ──> Power BI
```

## Features
- Guests, rooms, reservations, housekeeping CRUD
- Double-booking prevention (date overlap check with row lock)
- Check-in marks the room occupied
- Check-out generates the invoice, marks the room dirty, creates a cleaning task
- Finishing the cleaning task makes the room available
- Partial payments, with overpayment blocked
- Only admins can delete records or create users

## Run with Docker
```bash
docker compose up --build
docker compose run --rm --build etl     # build/refresh the warehouse
```
- App: http://localhost:5173
- API docs: http://localhost:8000/docs
- Admin: `admin@hotel.dev` / `admin12345`
- Staff: `staff@hotel.dev` / `staff12345`

## Run without Docker
Needs Python 3.11+, Node 20+ and a Postgres database `hotel`.
```bash
export DATABASE_URL=postgresql://hotel:hotel@localhost:5432/hotel
export JWT_SECRET=some-long-random-string-at-least-32-chars

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload

# second terminals
cd frontend && npm install && npm run dev

# ETL (same DATABASE_URL)
pip install -r etl/requirements.txt && python etl/pipeline.py
```

## Tests
```bash
cd backend
TEST_DATABASE_URL=postgresql://hotel:hotel@localhost:5432/hotel_test pytest
```
The test database is wiped on every run.

## Deploy (free tiers)
1. **Database:** create a Postgres on Neon, copy the connection string.
2. **API:** Render > New Web Service, root `backend`, build `pip install -r requirements.txt`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   Env: `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS=https://<your-frontend>`.
3. **Frontend:** Render Static Site or Vercel, root `frontend`, build `npm run build`, output `dist`,
   env `VITE_API_URL=https://<your-api>`. Add a rewrite of `/*` to `/index.html`.
4. **Seed once** from your machine with `DATABASE_URL` set to the Neon string. Change the demo passwords
   in `seed.py` first: they are public in this repo.

## Possible extensions
Alembic migrations, Airflow scheduling, dbt models, incremental loads, httpOnly-cookie auth.
