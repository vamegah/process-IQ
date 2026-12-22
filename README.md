# UCT ProcessIQ

AI-powered manufacturing process improvement platform. From manufacturing data to measurable improvement.

Version 1.0 is a standalone web application: a Django REST Framework backend, a Next.js frontend, PostgreSQL and Redis. It uses simulated datasets and uploaded CSV/Excel files only.

Before writing code, read `AGENTS.md` and `.kiro/steering/`. Work comes from `.kiro/specs/*/tasks.md`; decisions are in `docs/DECISIONS.md`.

## Repository layout

| Path | Contents |
|---|---|
| `backend/` | Django project (`config/`), apps (`apps/`), AI layer (`ai_engine/`) |
| `frontend/` | Next.js App Router application (`src/`) |
| `docs/` | Decisions, glossary, traceability |
| `.kiro/` | Steering rules, specs, hooks and policies |

## Run the stack with Docker

Requires Docker with Docker Compose.

```powershell
Copy-Item .env.example .env      # then replace every placeholder in .env
docker compose up --build
```

| Service | URL or port |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000/api/v1/ |
| PostgreSQL | localhost:5432 |

The backend applies database migrations when it starts. Stop with `Ctrl+C`; `docker compose down` removes the containers but keeps the database volume.

## Local development without Docker

Backend (Python 3.12):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py runserver
```

Frontend (Node 24):

```powershell
cd frontend
npm ci
npm run dev
```

## Verification commands

Run these before reporting any task complete (`.kiro/steering/03-verification.md`).

Backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest -q
```

Frontend:

```powershell
cd frontend
npm run lint
npx tsc --noEmit
npm test -- --run
```
