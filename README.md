# Iran Truck Tycoon

Status: FND-01 (backend foundation). No gameplay code yet.

## Run the backend (Linux or macOS, Python 3.12, Docker)
From the repository root:
```bash
cp .env.example .env          # then set DJANGO_SECRET_KEY
docker compose --env-file .env -f infra/docker-compose.yml up -d --wait
cd backend
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
set -a; . ../.env; set +a
python manage.py runserver
curl http://127.0.0.1:8000/api/v1/health
```
On Windows use WSL2.

## Test
In `backend/`, with the database running and `.env` loaded:
```bash
ruff check . && ruff format --check . && pytest
```
The database user needs CREATEDB (the Compose user has it).

## Documents
Start with docs/HANDOFF.md, then docs/TASKS.md and docs/DECISIONS.md.
