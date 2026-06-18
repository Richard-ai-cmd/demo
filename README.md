# GameWeb MVP

GameWeb is a course-deliverable MVP for browsing, generating, publishing, and playing web-based interactive games.

## Stack

- Frontend: React + Vite + TypeScript
- Backend: FastAPI + SQLAlchemy
- Database: SQLite
- Storage: local `storage/games/{game_id}` object-storage simulation
- Agent: template-based game generator

## Start

```bash
cp .env.example .env
docker compose up --build
```

Backend: http://localhost:8000
Frontend: http://localhost:5173

## Local Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m app.seed
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

## Local Frontend

```bash
cd frontend
npm install
npm run dev
```

## Seed Data

```bash
cd backend
python -m app.seed
```

Test account:

- Email: `demo@example.com`
- Password: `demo123456`

## MVP Flow

1. Register or log in.
2. Browse at least 3 games on Home.
3. Search and filter by tags.
4. Open details, like, favorite, and play.
5. Create a game from a prompt.
6. Confirm the generated game appears on Home and loads through `play_url`.
