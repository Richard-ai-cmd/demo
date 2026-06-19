# GameWeb MVP

GameWeb is a course-deliverable MVP for browsing, generating, publishing, and playing web-based interactive games.

## Stack

- Frontend: React + Vite + TypeScript
- Backend: FastAPI + SQLAlchemy
- Database: SQLite
- Storage: local object storage for fast tests, with MinIO as the real local object storage simulator
- Agent: template generator by default, optional HTML5 multi-agent generation with static QA repair loop

## Start

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

Backend: http://localhost:8000
Frontend: http://localhost:5173

This repository includes the current SQLite data snapshot in `data/gameweb.db` and the MinIO object snapshot in `minio-data/`. A fresh clone can start with the existing published games and generated artifacts already available.
The example backend env uses `LLM_PROVIDER=mock`, so Create works without a real LLM key. Switch to the DeepSeek/OpenAI-compatible settings below only when you want real model generation.

## Local Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

## Local Frontend

```bash
cd frontend
npm install
npm run dev
```

## Data Snapshot

The checked-in runtime data is intentionally small enough for the MVP:

- `data/gameweb.db`: SQLite metadata, users, tags, published/draft game records, task history, favorites, and uploaded-asset records.
- `minio-data/`: MinIO bucket data for generated game bundles, covers, metadata, and uploaded assets.

Do not commit `backend/.env`; it may contain real LLM credentials. Use `backend/.env.example` as the safe template.

## MVP Flow

1. Register or log in.
2. Browse at least 3 games on Home.
3. Search and filter by tags.
4. Open details, like, favorite, and play.
5. Create a game from a prompt.
6. Confirm the generated game appears on Home and loads through `play_url`.

## Env Config

Backend configuration is loaded from `backend/.env` by default. Set `GAMEWEB_ENV_FILE` to point to another dotenv file. Real environment variables override `backend/.env` values and should be used for deployment secrets. The frontend does not read this file.

Asset upload limits:

- `MAX_ASSET_UPLOAD_BYTES`: default `10485760`
- `ALLOWED_ASSET_CONTENT_TYPES`: comma-separated MIME type allowlist

Object storage:

- `OBJECT_STORAGE_PROVIDER`: `local` for the local filesystem simulator, `minio` for MinIO
- `OBJECT_STORAGE_BUCKET`: object bucket name used in artifact URLs
- `OBJECT_STORAGE_PUBLIC_BASE_URL`: public bucket URL; when empty, the local simulator serves `/assets/{bucket}/{key}`
- `OBJECT_STORAGE_ENDPOINT_URL`: required for MinIO, for example `http://localhost:9000`
- `OBJECT_STORAGE_ACCESS_KEY_ID` / `OBJECT_STORAGE_SECRET_ACCESS_KEY`: MinIO credentials

LLM settings:

- `LLM_PROVIDER`: `mock` uses the local template generator; `openai-compatible` calls a real Chat Completions API
- `LLM_BASE_URL`: OpenAI-compatible base URL, default `https://api.openai.com/v1`
- `LLM_MODEL`: model name used for generation
- `LLM_API_KEY`: required when `LLM_PROVIDER=openai-compatible`

Generation pipeline settings:

- `GENERATION_TARGET`: `html5`
- `GENERATION_MODE`: `template` for the stable local MVP path, `multi-agent` for GDD -> Programming -> QA
- `GENERATION_MAX_REPAIR_ATTEMPTS`: number of QA repair rounds before failing the task
- `GENERATION_MAX_HTML_BYTES`: maximum generated `index.html` size
- `GENERATION_QA_RUNTIME_CHECK`: reserved for browser runtime checks; current MVP uses static QA
- `GENERATION_ALLOW_EXTERNAL_NETWORK`: keep `false` for self-contained playable games

Create displays backend upload errors directly, including unsupported media type and size-limit failures.
Generated games are published as object keys such as `games/{task_id}/index.html`, `metadata.json`, and `cover.svg`; Play loads the backend-provided artifact URL in an iframe.

## Real LLM And Storage

For OpenAI:

```dotenv
GENERATION_TARGET=html5
GENERATION_MODE=multi-agent
GENERATION_MAX_REPAIR_ATTEMPTS=2
GENERATION_MAX_HTML_BYTES=500000
GENERATION_QA_RUNTIME_CHECK=false
GENERATION_ALLOW_EXTERNAL_NETWORK=false

LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=...
```

For DeepSeek, use the same OpenAI-compatible path:

```dotenv
GENERATION_TARGET=html5
GENERATION_MODE=multi-agent

LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
LLM_API_KEY=...
```

For MinIO local storage simulation:

```dotenv
OBJECT_STORAGE_PROVIDER=minio
OBJECT_STORAGE_BUCKET=gameweb
OBJECT_STORAGE_ENDPOINT_URL=http://localhost:9000
OBJECT_STORAGE_PUBLIC_BASE_URL=http://localhost:9000/gameweb
OBJECT_STORAGE_REGION=us-east-1
OBJECT_STORAGE_ACCESS_KEY_ID=minioadmin
OBJECT_STORAGE_SECRET_ACCESS_KEY=minioadmin
```

With Docker Compose, MinIO runs at `http://localhost:9000` and its console runs at `http://localhost:9001`. The `minio-init` service creates the `gameweb` bucket and enables anonymous download so the browser can load generated `index.html` files in the Play iframe. The backend container reads `backend/.env`; Docker Compose overrides the MinIO endpoint inside the container to `http://minio:9000` while keeping the browser-facing public URL at `http://localhost:9000/gameweb`.

## Current MVP Coverage

- Auth: email registration, login, logout, protected Create route, and form validation.
- Home: published game list, search, tag filtering, play counts, and published time.
- Detail: game metadata, like/favorite toggles, and API error state.
- Play: backend `play_url` iframe, remote artifact indicator, play count recording, restart control, and load/error state.
- Create: prompt submission, asset upload, task logs, object storage artifact manifest, generated-game link, and failed-task retry.

## HTML5 Multi-Agent Generation

The MVP does not require Unity. When `GENERATION_MODE=multi-agent`, Create uses a simple HTML5 pipeline:

1. Orchestrator creates one generation run and owns the repair loop.
2. Design Agent converts the prompt into `gameweb.gdd.v1` JSON.
3. Programming Agent generates one self-contained `index.html`; with `llm.provider = "mock"` it uses local templates, and with `openai-compatible` it calls the configured LLM.
4. QA Agent performs static checks: complete HTML, inline game script, score feedback, restart control, size limit, and no external network usage.
5. Failed QA reports are sent back to Programming Agent until `max_repair_attempts` is exhausted.

The artifact manifest stores `agent.mode = "multi-agent-html5"`, the GDD JSON, final QA report, QA history, repair count, storage object keys, and cost estimate.
