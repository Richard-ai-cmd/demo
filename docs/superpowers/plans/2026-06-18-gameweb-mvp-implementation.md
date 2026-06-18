# GameWeb MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a course-deliverable MVP for an AI interactive game generation and publishing platform.

**Architecture:** The system uses a React/Vite frontend, a FastAPI backend, SQLite for structured data, and a local file-backed object storage directory for generated game assets. The backend owns authentication, game metadata, generation tasks, and static game asset serving; the frontend consumes APIs and runs generated games through sandboxed iframes.

**Tech Stack:** React, Vite, TypeScript, FastAPI, SQLAlchemy, Pydantic, SQLite, pytest, Vitest, Playwright, Docker Compose.

---

## 1. Target Repository Structure

```text
GameWeb/
  README.md
  .env.example
  docker-compose.yml
  docs/
    acceptance-criteria.md
    test-design.md
    superpowers/
      specs/
        2026-06-18-gameweb-mvp-design.md
      plans/
        2026-06-18-gameweb-mvp-implementation.md
  backend/
    requirements.txt
    Dockerfile
    app/
      main.py
      config.py
      database.py
      dependencies.py
      models.py
      schemas.py
      seed.py
      routers/
        auth.py
        games.py
        generation.py
        assets.py
      services/
        auth_service.py
        game_service.py
        generation_service.py
        storage_service.py
      agents/
        template_agent.py
        templates/
          clicker.py
          dodger.py
          quiz.py
    tests/
      conftest.py
      test_auth.py
      test_games.py
      test_generation.py
      test_storage.py
  frontend/
    package.json
    vite.config.ts
    tsconfig.json
    Dockerfile
    src/
      main.tsx
      App.tsx
      api/
        client.ts
        auth.ts
        games.ts
        generation.ts
      components/
        Layout.tsx
        GameCard.tsx
        ProtectedRoute.tsx
        TaskProgress.tsx
      pages/
        LoginPage.tsx
        RegisterPage.tsx
        HomePage.tsx
        GameDetailPage.tsx
        PlayPage.tsx
        CreatePage.tsx
      styles/
        global.css
    tests/
      auth.test.tsx
      home.test.tsx
      create.test.tsx
    e2e/
      mvp-flow.spec.ts
  storage/
    .gitkeep
```

## 2. File Responsibilities

- `backend/app/main.py`: FastAPI app creation, CORS, router mounting, static asset mounting.
- `backend/app/config.py`: environment variables and default configuration.
- `backend/app/database.py`: SQLAlchemy engine, session factory, database initialization.
- `backend/app/dependencies.py`: current user dependency and shared request dependencies.
- `backend/app/models.py`: database tables and relationships.
- `backend/app/schemas.py`: Pydantic request and response models.
- `backend/app/routers/auth.py`: register, login, logout, current user API.
- `backend/app/routers/games.py`: list, detail, play count, like, favorite API.
- `backend/app/routers/generation.py`: create task, get task, retry task API.
- `backend/app/routers/assets.py`: upload file API.
- `backend/app/services/auth_service.py`: password hashing, JWT creation, credential validation.
- `backend/app/services/game_service.py`: game listing, filters, like/favorite toggles, play count.
- `backend/app/services/generation_service.py`: generation task lifecycle and publishing.
- `backend/app/services/storage_service.py`: safe storage path creation and asset writes.
- `backend/app/agents/template_agent.py`: template selection and generation orchestration.
- `backend/app/agents/templates/*.py`: concrete HTML game templates.
- `backend/app/seed.py`: deterministic seed data and sample generated game assets.
- `frontend/src/api/*.ts`: typed API calls.
- `frontend/src/components/*.tsx`: reusable UI components.
- `frontend/src/pages/*.tsx`: route-level pages.
- `docs/acceptance-criteria.md`: evaluator-facing acceptance criteria.
- `docs/test-design.md`: unit, integration, E2E, and manual test plan.

## 3. Implementation Tasks

### Task 1: Project Scaffold

**Files:**
- Create: `README.md`
- Create: `.env.example`
- Create: `docker-compose.yml`
- Create: `backend/requirements.txt`
- Create: `backend/Dockerfile`
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/Dockerfile`
- Create: `storage/.gitkeep`

- [ ] **Step 1: Add environment template**

Create `.env.example`:

```bash
DATABASE_URL=sqlite:///./data/gameweb.db
JWT_SECRET=change-me-in-local-env
JWT_EXPIRE_MINUTES=1440
STORAGE_ROOT=./storage
PUBLIC_ASSET_BASE_URL=http://localhost:8000/assets
FRONTEND_ORIGIN=http://localhost:5173
LLM_PROVIDER=mock
LLM_API_KEY=
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
```

- [ ] **Step 2: Add backend dependencies**

Create `backend/requirements.txt`:

```text
fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlalchemy==2.0.36
pydantic==2.10.4
pydantic-settings==2.7.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.20
pytest==8.3.4
httpx==0.28.1
```

- [ ] **Step 3: Add frontend package manifest**

Create `frontend/package.json`:

```json
{
  "scripts": {
    "dev": "vite --host 0.0.0.0",
    "build": "tsc && vite build",
    "test": "vitest run",
    "e2e": "playwright test"
  },
  "dependencies": {
    "@vitejs/plugin-react": "latest",
    "vite": "latest",
    "typescript": "latest",
    "react": "latest",
    "react-dom": "latest",
    "react-router-dom": "latest",
    "lucide-react": "latest"
  },
  "devDependencies": {
    "@testing-library/react": "latest",
    "@testing-library/jest-dom": "latest",
    "@playwright/test": "latest",
    "vitest": "latest",
    "jsdom": "latest"
  }
}
```

- [ ] **Step 4: Add Docker Compose**

Create `docker-compose.yml`:

```yaml
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./storage:/app/storage
      - ./data:/app/data
  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    environment:
      - VITE_API_BASE_URL=http://localhost:8000
    depends_on:
      - backend
```

- [ ] **Step 5: Verify scaffold files exist**

Run: `git status --short`

Expected: new scaffold files appear under root, `backend/`, `frontend/`, and `storage/`.

- [ ] **Step 6: Commit**

```bash
git add README.md .env.example docker-compose.yml backend frontend storage
git commit -m "chore: scaffold GameWeb MVP"
```

### Task 2: Backend App Foundation

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`
- Create: `backend/app/dependencies.py`
- Create: `backend/app/models.py`
- Create: `backend/app/schemas.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Write a health check test**

Create `backend/tests/conftest.py`:

```python
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["STORAGE_ROOT"] = tempfile.mkdtemp()
os.environ["PUBLIC_ASSET_BASE_URL"] = "http://testserver/assets"
os.environ["FRONTEND_ORIGIN"] = "http://localhost:5173"

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)
```

Create `backend/tests/test_health.py`:

```python
def test_health_returns_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_health.py -v`

Expected: FAIL because `app.main` does not exist.

- [ ] **Step 3: Implement app foundation**

Create `backend/app/config.py`:

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/gameweb.db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 1440
    storage_root: str = "./storage"
    public_asset_base_url: str = "http://localhost:8000/assets"
    frontend_origin: str = "http://localhost:5173"
    llm_provider: str = "mock"
    llm_api_key: str = ""


settings = Settings()
```

Create `backend/app/database.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

Create `backend/app/models.py` with an empty import-safe model base file:

```python
from app.database import Base
```

Create `backend/app/schemas.py`:

```python
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
```

Create `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)
    app = FastAPI(title="GameWeb MVP")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/assets", StaticFiles(directory=settings.storage_root), name="assets")

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/test_health.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests
git commit -m "feat: add backend app foundation"
```

### Task 3: Backend Data Models and Schemas

**Files:**
- Modify: `backend/app/models.py`
- Modify: `backend/app/schemas.py`
- Create: `backend/tests/test_models.py`

- [ ] **Step 1: Add model creation test**

Create `backend/tests/test_models.py`:

```python
from app.models import Game, GenerationTask, Tag, User


def test_core_models_can_be_created():
    user = User(email="demo@example.com", password_hash="hash", display_name="Demo")
    tag = Tag(name="Arcade")
    game = Game(
        title="Click Star",
        slug="click-star",
        description="Click stars to score.",
        author=user,
        cover_url="/assets/games/click-star/cover.png",
        play_url="/assets/games/click-star/index.html",
        manifest_url="/assets/games/click-star/metadata.json",
        status="published",
    )
    task = GenerationTask(user=user, prompt="make a click game", status="pending", progress=0)

    assert user.email == "demo@example.com"
    assert tag.name == "Arcade"
    assert game.play_url.endswith("index.html")
    assert task.status == "pending"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_models.py -v`

Expected: FAIL because model classes do not exist.

- [ ] **Step 3: Implement models**

Replace `backend/app/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    display_name: Mapped[str] = mapped_column(String)
    avatar_url: Mapped[str | None] = mapped_column(String, nullable=True)
    provider: Mapped[str] = mapped_column(String, default="local")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    games: Mapped[list["Game"]] = relationship(back_populates="author")
    generation_tasks: Mapped[list["GenerationTask"]] = relationship(back_populates="user")


class Game(Base):
    __tablename__ = "games"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(String)
    slug: Mapped[str] = mapped_column(String, unique=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    cover_url: Mapped[str] = mapped_column(String)
    play_url: Mapped[str] = mapped_column(String)
    manifest_url: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="published")
    source_task_id: Mapped[str | None] = mapped_column(String, nullable=True)
    play_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    author: Mapped[User] = relationship(back_populates="games")
    tags: Mapped[list["Tag"]] = relationship(secondary="game_tags", back_populates="games")


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)

    games: Mapped[list[Game]] = relationship(secondary="game_tags", back_populates="tags")


class GameTag(Base):
    __tablename__ = "game_tags"

    game_id: Mapped[str] = mapped_column(ForeignKey("games.id"), primary_key=True)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), primary_key=True)


class GenerationTask(Base):
    __tablename__ = "generation_tasks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    prompt: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="pending")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    logs: Mapped[str] = mapped_column(Text, default="[]")
    result_game_id: Mapped[str | None] = mapped_column(String, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="generation_tasks")


class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_like_user_game"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    game_id: Mapped[str] = mapped_column(ForeignKey("games.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_favorite_user_game"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    game_id: Mapped[str] = mapped_column(ForeignKey("games.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class UploadedAsset(Base):
    __tablename__ = "uploaded_assets"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    task_id: Mapped[str | None] = mapped_column(ForeignKey("generation_tasks.id"), nullable=True)
    file_name: Mapped[str] = mapped_column(String)
    file_type: Mapped[str] = mapped_column(String)
    file_url: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/test_models.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/models.py backend/tests/test_models.py
git commit -m "feat: add core data models"
```

### Task 4: Authentication Backend

**Files:**
- Create: `backend/app/services/auth_service.py`
- Create: `backend/app/routers/auth.py`
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/schemas.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_auth.py`

- [ ] **Step 1: Write auth API tests**

Create `backend/tests/test_auth.py`:

```python
def test_register_login_me_logout_flow(client):
    register = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "secret123", "display_name": "User"},
    )
    assert register.status_code == 201
    assert register.json()["email"] == "user@example.com"

    login = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "secret123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["display_name"] == "User"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert logout.json() == {"message": "logged out"}


def test_login_rejects_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"email": "bad@example.com", "password": "secret123", "display_name": "Bad"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "bad@example.com", "password": "wrong"},
    )
    assert response.status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_auth.py -v`

Expected: FAIL because auth routes do not exist.

- [ ] **Step 3: Implement auth schemas**

Append to `backend/app/schemas.py`:

```python
from datetime import datetime
from pydantic import EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    display_name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str
    avatar_url: str | None = None
    provider: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

- [ ] **Step 4: Implement auth service and routes**

Create `backend/app/services/auth_service.py`:

```python
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(user: User) -> str:
    expires = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode({"sub": user.id, "exp": expires}, settings.jwt_secret, algorithm="HS256")


def register_user(db: Session, email: str, password: str, display_name: str) -> User:
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=email, password_hash=hash_password(password), display_name=display_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return user
```

Create `backend/app/dependencies.py`:

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
```

Create `backend/app/routers/auth.py`:

```python
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import authenticate_user, create_access_token, register_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    return register_user(db, payload.email, payload.password, payload.display_name)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)
    return TokenResponse(access_token=create_access_token(user))


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "logged out"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
```

Modify `backend/app/main.py` to include the router:

```python
from app.routers import auth

# inside create_app before health route
app.include_router(auth.router)
```

- [ ] **Step 5: Run auth tests**

Run: `cd backend && pytest tests/test_auth.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app backend/tests/test_auth.py
git commit -m "feat: add email authentication"
```

### Task 5: Game Browsing Backend

**Files:**
- Create: `backend/app/services/game_service.py`
- Create: `backend/app/routers/games.py`
- Modify: `backend/app/schemas.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_games.py`

- [ ] **Step 1: Write games API tests**

Create `backend/tests/test_games.py`:

```python
from datetime import datetime

from app.database import SessionLocal
from app.models import Game, Tag, User


def seed_game():
    db = SessionLocal()
    user = User(email="author@example.com", password_hash="hash", display_name="Author")
    tag = Tag(name="Arcade")
    game = Game(
        title="Click Star",
        slug="click-star",
        description="Click stars to score.",
        author=user,
        cover_url="/assets/games/click-star/cover.png",
        play_url="/assets/games/click-star/index.html",
        manifest_url="/assets/games/click-star/metadata.json",
        status="published",
        published_at=datetime.utcnow(),
    )
    game.tags.append(tag)
    db.add(game)
    db.commit()
    game_id = game.id
    db.close()
    return game_id


def test_list_games_supports_search_and_tag(client):
    seed_game()
    response = client.get("/api/games?q=click&tag=Arcade")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["title"] == "Click Star"


def test_get_game_and_increment_play_count(client):
    game_id = seed_game()
    detail = client.get(f"/api/games/{game_id}")
    assert detail.status_code == 200
    assert detail.json()["play_count"] == 0

    play = client.post(f"/api/games/{game_id}/play")
    assert play.status_code == 200
    assert play.json()["play_count"] == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_games.py -v`

Expected: FAIL because game routes do not exist.

- [ ] **Step 3: Implement game schemas, service, and router**

Append to `backend/app/schemas.py`:

```python
class GameListItem(BaseModel):
    id: str
    title: str
    description: str
    author_name: str
    cover_url: str
    play_url: str
    tags: list[str]
    play_count: int
    published_at: datetime | None


class GameListResponse(BaseModel):
    items: list[GameListItem]


class GameDetailResponse(GameListItem):
    manifest_url: str
    like_count: int
    favorite_count: int
```

Create `backend/app/services/game_service.py`:

```python
from sqlalchemy.orm import Session

from app.models import Favorite, Game, Like, Tag
from app.schemas import GameDetailResponse, GameListItem


def to_game_item(game: Game) -> GameListItem:
    return GameListItem(
        id=game.id,
        title=game.title,
        description=game.description,
        author_name=game.author.display_name,
        cover_url=game.cover_url,
        play_url=game.play_url,
        tags=[tag.name for tag in game.tags],
        play_count=game.play_count,
        published_at=game.published_at,
    )


def list_games(db: Session, q: str | None = None, tag: str | None = None) -> list[GameListItem]:
    query = db.query(Game).filter(Game.status == "published")
    if q:
        query = query.filter(Game.title.ilike(f"%{q}%") | Game.description.ilike(f"%{q}%"))
    if tag:
        query = query.join(Game.tags).filter(Tag.name == tag)
    return [to_game_item(game) for game in query.order_by(Game.published_at.desc()).all()]


def get_game_detail(db: Session, game_id: str) -> GameDetailResponse | None:
    game = db.get(Game, game_id)
    if game is None:
        return None
    item = to_game_item(game)
    return GameDetailResponse(
        **item.model_dump(),
        manifest_url=game.manifest_url,
        like_count=db.query(Like).filter(Like.game_id == game_id).count(),
        favorite_count=db.query(Favorite).filter(Favorite.game_id == game_id).count(),
    )


def increment_play_count(db: Session, game_id: str) -> Game:
    game = db.get(Game, game_id)
    if game is None:
        raise ValueError("Game not found")
    game.play_count += 1
    db.commit()
    db.refresh(game)
    return game
```

Create `backend/app/routers/games.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import GameDetailResponse, GameListResponse
from app.services.game_service import get_game_detail, increment_play_count, list_games

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("", response_model=GameListResponse)
def games(q: str | None = None, tag: str | None = None, db: Session = Depends(get_db)):
    return GameListResponse(items=list_games(db, q=q, tag=tag))


@router.get("/{game_id}", response_model=GameDetailResponse)
def game_detail(game_id: str, db: Session = Depends(get_db)):
    game = get_game_detail(db, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@router.post("/{game_id}/play")
def record_play(game_id: str, db: Session = Depends(get_db)):
    try:
        game = increment_play_count(db, game_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc
    return {"play_count": game.play_count}
```

Modify `backend/app/main.py` to include the router:

```python
from app.routers import games

app.include_router(games.router)
```

- [ ] **Step 4: Run games tests**

Run: `cd backend && pytest tests/test_games.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests/test_games.py
git commit -m "feat: add game browsing api"
```

### Task 6: Storage and Template Agent

**Files:**
- Create: `backend/app/services/storage_service.py`
- Create: `backend/app/agents/template_agent.py`
- Create: `backend/app/agents/templates/clicker.py`
- Create: `backend/app/agents/templates/dodger.py`
- Create: `backend/app/agents/templates/quiz.py`
- Create: `backend/tests/test_storage.py`

- [ ] **Step 1: Write storage and agent tests**

Create `backend/tests/test_storage.py`:

```python
from pathlib import Path

from app.agents.template_agent import generate_game_bundle


def test_template_agent_generates_bundle(tmp_path):
    result = generate_game_bundle(
        storage_root=str(tmp_path),
        game_id="game-1",
        title="Meteor Dodge",
        prompt="make a dodging game about meteors",
        tags=["Action"],
    )

    assert result.play_url.endswith("/assets/games/game-1/index.html")
    assert result.manifest_url.endswith("/assets/games/game-1/metadata.json")
    assert Path(tmp_path / "games" / "game-1" / "index.html").exists()
    assert Path(tmp_path / "games" / "game-1" / "metadata.json").exists()
    assert Path(tmp_path / "games" / "game-1" / "cover.png").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_storage.py -v`

Expected: FAIL because template agent does not exist.

- [ ] **Step 3: Implement storage result and templates**

Create `backend/app/agents/template_agent.py`:

```python
import json
from dataclasses import dataclass
from pathlib import Path

from app.agents.templates.clicker import render_clicker
from app.agents.templates.dodger import render_dodger
from app.agents.templates.quiz import render_quiz
from app.config import settings


@dataclass
class BundleResult:
    play_url: str
    manifest_url: str
    cover_url: str


def select_template(prompt: str) -> str:
    text = prompt.lower()
    if "quiz" in text or "问答" in text or "知识" in text:
        return "quiz"
    if "dodge" in text or "躲避" in text or "meteor" in text or "陨石" in text:
        return "dodger"
    return "clicker"


def render_template(template: str, title: str, prompt: str) -> str:
    if template == "quiz":
        return render_quiz(title, prompt)
    if template == "dodger":
        return render_dodger(title, prompt)
    return render_clicker(title, prompt)


def generate_game_bundle(
    storage_root: str,
    game_id: str,
    title: str,
    prompt: str,
    tags: list[str],
) -> BundleResult:
    template = select_template(prompt)
    root = Path(storage_root) / "games" / game_id
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.html").write_text(render_template(template, title, prompt), encoding="utf-8")
    (root / "metadata.json").write_text(
        json.dumps({"id": game_id, "title": title, "template": template, "tags": tags}, ensure_ascii=False),
        encoding="utf-8",
    )
    (root / "cover.png").write_bytes(b"placeholder-cover")
    base = settings.public_asset_base_url.rstrip("/")
    return BundleResult(
        play_url=f"{base}/games/{game_id}/index.html",
        manifest_url=f"{base}/games/{game_id}/metadata.json",
        cover_url=f"{base}/games/{game_id}/cover.png",
    )
```

Create `backend/app/agents/templates/clicker.py`:

```python
def render_clicker(title: str, prompt: str) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title></head>
<body><h1>{title}</h1><p>{prompt}</p><button id="target">Click</button><p>Score: <span id="score">0</span></p>
<script>let s=0;document.getElementById('target').onclick=()=>document.getElementById('score').textContent=++s;</script>
</body></html>"""
```

Create `backend/app/agents/templates/dodger.py`:

```python
def render_dodger(title: str, prompt: str) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title></head>
<body><h1>{title}</h1><p>{prompt}</p><canvas id="game" width="480" height="320"></canvas>
<script>
const c=document.getElementById('game'),x=c.getContext('2d');let px=220,ox=40,oy=0,score=0;
document.onkeydown=e=>{{if(e.key==='ArrowLeft')px-=20;if(e.key==='ArrowRight')px+=20;}};
setInterval(()=>{{x.clearRect(0,0,480,320);oy+=8;if(oy>320){{oy=0;ox=Math.random()*460;score++;}}x.fillRect(px,285,40,20);x.fillRect(ox,oy,20,20);x.fillText('Score '+score,10,20);}},50);
</script></body></html>"""
```

Create `backend/app/agents/templates/quiz.py`:

```python
def render_quiz(title: str, prompt: str) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title></head>
<body><h1>{title}</h1><p>{prompt}</p><p>Which option starts the game?</p>
<button onclick="answer(true)">Start</button><button onclick="answer(false)">Exit</button><p id="result"></p>
<script>function answer(ok){{document.getElementById('result').textContent=ok?'Correct!':'Try again';}}</script>
</body></html>"""
```

- [ ] **Step 4: Run storage tests**

Run: `cd backend && pytest tests/test_storage.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agents backend/tests/test_storage.py
git commit -m "feat: add template game generator"
```

### Task 7: Generation Task Backend

**Files:**
- Create: `backend/app/services/generation_service.py`
- Create: `backend/app/routers/generation.py`
- Modify: `backend/app/schemas.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_generation.py`

- [ ] **Step 1: Write generation tests**

Create `backend/tests/test_generation.py`:

```python
def auth_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "creator@example.com", "password": "secret123", "display_name": "Creator"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "creator@example.com", "password": "secret123"},
    )
    return response.json()["access_token"]


def test_create_generation_task_publishes_game(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a meteor dodging game", "title": "Meteor Dodge", "tags": ["Action"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "succeeded"
    assert body["progress"] == 100
    assert body["result_game_id"] is not None

    games = client.get("/api/games?q=Meteor")
    assert games.status_code == 200
    assert games.json()["items"][0]["title"] == "Meteor Dodge"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_generation.py -v`

Expected: FAIL because generation route does not exist.

- [ ] **Step 3: Implement generation schemas and service**

Append to `backend/app/schemas.py`:

```python
class GenerationTaskCreate(BaseModel):
    prompt: str
    title: str | None = None
    tags: list[str] = []
    difficulty: str | None = None


class GenerationTaskResponse(BaseModel):
    id: str
    prompt: str
    status: str
    progress: int
    logs: str
    result_game_id: str | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}
```

Create `backend/app/services/generation_service.py`:

```python
import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.agents.template_agent import generate_game_bundle
from app.config import settings
from app.models import Game, GenerationTask, Tag, User


def slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-") or "generated-game"


def create_generation_task(
    db: Session,
    user: User,
    prompt: str,
    title: str | None,
    tags: list[str],
) -> GenerationTask:
    task = GenerationTask(user=user, prompt=prompt, status="running", progress=20, logs="[]")
    db.add(task)
    db.commit()
    db.refresh(task)
    try:
        game_title = title or "Generated Game"
        bundle = generate_game_bundle(settings.storage_root, task.id, game_title, prompt, tags)
        game = Game(
            title=game_title,
            slug=f"{slugify(game_title)}-{task.id[:8]}",
            description=prompt,
            author=user,
            cover_url=bundle.cover_url,
            play_url=bundle.play_url,
            manifest_url=bundle.manifest_url,
            status="published",
            source_task_id=task.id,
            published_at=datetime.utcnow(),
        )
        for tag_name in tags:
            tag = db.query(Tag).filter(Tag.name == tag_name).first() or Tag(name=tag_name)
            game.tags.append(tag)
        db.add(game)
        db.flush()
        task.status = "succeeded"
        task.progress = 100
        task.result_game_id = game.id
        task.logs = json.dumps(["Task created", "Template selected", "Bundle generated", "Game published"])
        db.commit()
        db.refresh(task)
        return task
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)
        task.logs = json.dumps(["Task created", "Generation failed"])
        db.commit()
        db.refresh(task)
        return task
```

Create `backend/app/routers/generation.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import GenerationTask, User
from app.schemas import GenerationTaskCreate, GenerationTaskResponse
from app.services.generation_service import create_generation_task

router = APIRouter(prefix="/api/generation-tasks", tags=["generation"])


@router.post("", response_model=GenerationTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: GenerationTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_generation_task(db, current_user, payload.prompt, payload.title, payload.tags)


@router.get("/{task_id}", response_model=GenerationTaskResponse)
def get_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/retry", response_model=GenerationTaskResponse)
def retry_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return create_generation_task(db, current_user, task.prompt, None, [])
```

Modify `backend/app/main.py`:

```python
from app.routers import generation

app.include_router(generation.router)
```

- [ ] **Step 4: Run generation tests**

Run: `cd backend && pytest tests/test_generation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app backend/tests/test_generation.py
git commit -m "feat: add generation task flow"
```

### Task 8: Seed Data and README

**Files:**
- Create: `backend/app/seed.py`
- Modify: `README.md`

- [ ] **Step 1: Implement seed script**

Create `backend/app/seed.py`:

```python
from datetime import datetime

from app.agents.template_agent import generate_game_bundle
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Game, Tag, User
from app.services.auth_service import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(User).filter(User.email == "demo@example.com").first():
        db.close()
        return
    user = User(email="demo@example.com", password_hash=hash_password("demo123456"), display_name="Demo User")
    db.add(user)
    tags = [Tag(name=name) for name in ["Arcade", "Puzzle", "Quiz", "Action", "Casual"]]
    db.add_all(tags)
    db.flush()
    samples = [
        ("Star Clicker", "Click stars as fast as possible.", ["Arcade", "Casual"]),
        ("Meteor Dodge", "Dodge falling meteors.", ["Action"]),
        ("Knowledge Quiz", "Answer quick quiz questions.", ["Quiz"]),
    ]
    for title, prompt, tag_names in samples:
        bundle = generate_game_bundle(settings.storage_root, title.lower().replace(" ", "-"), title, prompt, tag_names)
        game = Game(
            title=title,
            slug=title.lower().replace(" ", "-"),
            description=prompt,
            author=user,
            cover_url=bundle.cover_url,
            play_url=bundle.play_url,
            manifest_url=bundle.manifest_url,
            status="published",
            published_at=datetime.utcnow(),
        )
        game.tags.extend([tag for tag in tags if tag.name in tag_names])
        db.add(game)
    db.commit()
    db.close()


if __name__ == "__main__":
    seed()
```

- [ ] **Step 2: Add README**

Create `README.md`:

```markdown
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
```

- [ ] **Step 3: Commit**

```bash
git add README.md backend/app/seed.py
git commit -m "docs: add seed data and readme"
```

### Task 9: Frontend Foundation and Routes

**Files:**
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles/global.css`
- Create: `frontend/src/components/Layout.tsx`
- Create: `frontend/src/components/ProtectedRoute.tsx`
- Create: `frontend/src/pages/LoginPage.tsx`
- Create: `frontend/src/pages/RegisterPage.tsx`
- Create: `frontend/src/pages/HomePage.tsx`
- Create: `frontend/src/pages/GameDetailPage.tsx`
- Create: `frontend/src/pages/PlayPage.tsx`
- Create: `frontend/src/pages/CreatePage.tsx`

- [ ] **Step 1: Create app routes**

Create `frontend/src/App.tsx`:

```tsx
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CreatePage } from "./pages/CreatePage";
import { GameDetailPage } from "./pages/GameDetailPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { PlayPage } from "./pages/PlayPage";
import { RegisterPage } from "./pages/RegisterPage";

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/games/:id" element={<GameDetailPage />} />
          <Route path="/play/:id" element={<PlayPage />} />
          <Route path="/create" element={<CreatePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
```

- [ ] **Step 2: Create entry point**

Create `frontend/src/main.tsx`:

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./styles/global.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

- [ ] **Step 3: Create layout, styles, and route pages**

Create `frontend/src/components/Layout.tsx`:

```tsx
import { Link } from "react-router-dom";

export function Layout({ children }: { children: React.ReactNode }) {
  const isLoggedIn = Boolean(localStorage.getItem("access_token"));
  return (
    <div className="app-shell">
      <header className="topbar">
        <Link className="brand" to="/">GameWeb</Link>
        <nav>
          <Link to="/">Home</Link>
          <Link to="/create">Create</Link>
          {isLoggedIn ? <button onClick={() => { localStorage.removeItem("access_token"); location.href = "/"; }}>Logout</button> : <Link to="/login">Login</Link>}
        </nav>
      </header>
      {children}
    </div>
  );
}
```

Create `frontend/src/components/ProtectedRoute.tsx`:

```tsx
import { Navigate } from "react-router-dom";

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  return localStorage.getItem("access_token") ? children : <Navigate to="/login" replace />;
}
```

Create `frontend/src/styles/global.css`:

```css
* { box-sizing: border-box; }
body { margin: 0; font-family: Inter, system-ui, sans-serif; background: #f7f7f5; color: #1f2933; }
a { color: inherit; text-decoration: none; }
button, input, textarea { font: inherit; }
.app-shell { min-height: 100vh; }
.topbar { height: 64px; display: flex; align-items: center; justify-content: space-between; padding: 0 32px; background: #ffffff; border-bottom: 1px solid #e2e5e9; }
.brand { font-weight: 800; font-size: 20px; }
.topbar nav { display: flex; gap: 18px; align-items: center; }
.page { max-width: 1120px; margin: 0 auto; padding: 32px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
.card { background: #ffffff; border: 1px solid #e2e5e9; border-radius: 8px; padding: 16px; }
.form { display: grid; gap: 12px; max-width: 520px; }
.form input, .form textarea { width: 100%; padding: 10px 12px; border: 1px solid #cfd6dd; border-radius: 6px; }
.primary { background: #1f6feb; color: white; border: 0; border-radius: 6px; padding: 10px 14px; cursor: pointer; }
.game-frame { width: 100%; min-height: 620px; border: 1px solid #cfd6dd; background: white; }
```

Create `frontend/src/pages/HomePage.tsx`:

```tsx
export function HomePage() {
  return <main className="page"><h1>GameWeb</h1><p>Browse and play generated web games.</p></main>;
}
```

Create `frontend/src/pages/LoginPage.tsx`:

```tsx
export function LoginPage() {
  return <main className="page"><h1>Login</h1></main>;
}
```

Create `frontend/src/pages/RegisterPage.tsx`:

```tsx
export function RegisterPage() {
  return <main className="page"><h1>Register</h1></main>;
}
```

Create `frontend/src/pages/GameDetailPage.tsx`:

```tsx
export function GameDetailPage() {
  return <main className="page"><h1>Game Detail</h1></main>;
}
```

Create `frontend/src/pages/PlayPage.tsx`:

```tsx
export function PlayPage() {
  return <main className="page"><h1>Play</h1></main>;
}
```

Create `frontend/src/pages/CreatePage.tsx`:

```tsx
export function CreatePage() {
  return <main className="page"><h1>Create</h1></main>;
}
```

- [ ] **Step 4: Run frontend build**

Run: `cd frontend && npm install && npm run build`

Expected: build succeeds.

- [ ] **Step 5: Commit**

```bash
git add frontend/src frontend/package.json frontend/vite.config.ts frontend/tsconfig.json
git commit -m "feat: add frontend route foundation"
```

### Task 10: Frontend API Client and Auth Pages

**Files:**
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/auth.ts`
- Modify: `frontend/src/pages/LoginPage.tsx`
- Modify: `frontend/src/pages/RegisterPage.tsx`
- Modify: `frontend/src/components/Layout.tsx`

- [ ] **Step 1: Add API client**

Create `frontend/src/api/client.ts`:

```ts
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export function getToken() {
  return localStorage.getItem("access_token");
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<T>;
}
```

Create `frontend/src/api/auth.ts`:

```ts
import { apiFetch } from "./client";

export type User = { id: string; email: string; display_name: string };
export type TokenResponse = { access_token: string; token_type: string };

export function login(email: string, password: string) {
  return apiFetch<TokenResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function register(email: string, password: string, display_name: string) {
  return apiFetch<User>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password, display_name }),
  });
}

export function me() {
  return apiFetch<User>("/api/auth/me");
}
```

- [ ] **Step 2: Implement Login and Register pages**

Replace `frontend/src/pages/LoginPage.tsx`:

```tsx
import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../api/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const token = await login(email, password);
      localStorage.setItem("access_token", token.access_token);
      navigate("/");
    } catch {
      setError("Login failed. Check your email and password.");
    }
  }

  return (
    <main className="page">
      <h1>Login</h1>
      <form className="form" onSubmit={onSubmit}>
        <input aria-label="Email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
        <input aria-label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" />
        {error && <p role="alert">{error}</p>}
        <button className="primary" type="submit">Login</button>
      </form>
    </main>
  );
}
```

Replace `frontend/src/pages/RegisterPage.tsx`:

```tsx
import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { register } from "../api/auth";

export function RegisterPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await register(email, password, displayName);
      navigate("/login");
    } catch {
      setError("Registration failed. Use a different email.");
    }
  }

  return (
    <main className="page">
      <h1>Register</h1>
      <form className="form" onSubmit={onSubmit}>
        <input aria-label="Email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
        <input aria-label="Display name" value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder="Display name" />
        <input aria-label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" />
        {error && <p role="alert">{error}</p>}
        <button className="primary" type="submit">Register</button>
      </form>
    </main>
  );
}
```

Replace `frontend/src/components/Layout.tsx` with the Task 9 version if it does not already include the logout button and Home/Create/Login links.

- [ ] **Step 3: Run frontend build**

Run: `cd frontend && npm run build`

Expected: build succeeds.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/api frontend/src/pages/LoginPage.tsx frontend/src/pages/RegisterPage.tsx frontend/src/components/Layout.tsx
git commit -m "feat: add frontend authentication"
```

### Task 11: Frontend Home, Detail, Play, and Create

**Files:**
- Create: `frontend/src/api/games.ts`
- Create: `frontend/src/api/generation.ts`
- Create: `frontend/src/components/GameCard.tsx`
- Create: `frontend/src/components/TaskProgress.tsx`
- Modify: `frontend/src/pages/HomePage.tsx`
- Modify: `frontend/src/pages/GameDetailPage.tsx`
- Modify: `frontend/src/pages/PlayPage.tsx`
- Modify: `frontend/src/pages/CreatePage.tsx`

- [ ] **Step 1: Add games and generation API modules**

Create `frontend/src/api/games.ts`:

```ts
import { apiFetch } from "./client";

export type GameListItem = {
  id: string;
  title: string;
  description: string;
  author_name: string;
  cover_url: string;
  play_url: string;
  tags: string[];
  play_count: number;
  published_at: string | null;
};

export type GameDetail = GameListItem & {
  manifest_url: string;
  like_count: number;
  favorite_count: number;
};

export function listGames(params: { q?: string; tag?: string } = {}) {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.tag) search.set("tag", params.tag);
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return apiFetch<{ items: GameListItem[] }>(`/api/games${suffix}`);
}

export function getGame(id: string) {
  return apiFetch<GameDetail>(`/api/games/${id}`);
}

export function recordPlay(id: string) {
  return apiFetch<{ play_count: number }>(`/api/games/${id}/play`, { method: "POST" });
}
```

Create `frontend/src/api/generation.ts`:

```ts
import { apiFetch } from "./client";

export type GenerationTask = {
  id: string;
  prompt: string;
  status: "pending" | "running" | "succeeded" | "failed";
  progress: number;
  logs: string;
  result_game_id: string | null;
  error_message: string | null;
};

export function createGenerationTask(payload: { prompt: string; title?: string; tags: string[] }) {
  return apiFetch<GenerationTask>("/api/generation-tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getGenerationTask(id: string) {
  return apiFetch<GenerationTask>(`/api/generation-tasks/${id}`);
}
```

- [ ] **Step 2: Implement Home page**

Create `frontend/src/components/GameCard.tsx`:

```tsx
import { Link } from "react-router-dom";
import type { GameListItem } from "../api/games";

export function GameCard({ game }: { game: GameListItem }) {
  return (
    <article className="card">
      <img src={game.cover_url} alt="" style={{ width: "100%", height: 120, objectFit: "cover" }} />
      <h2>{game.title}</h2>
      <p>{game.description}</p>
      <p>{game.tags.join(", ")}</p>
      <p>By {game.author_name} · Plays {game.play_count}</p>
      <Link to={`/games/${game.id}`}>Detail</Link>{" "}
      <Link to={`/play/${game.id}`}>Play</Link>
    </article>
  );
}
```

Replace `frontend/src/pages/HomePage.tsx`:

```tsx
import { useEffect, useState } from "react";
import { GameCard } from "../components/GameCard";
import { GameListItem, listGames } from "../api/games";

export function HomePage() {
  const [games, setGames] = useState<GameListItem[]>([]);
  const [q, setQ] = useState("");
  const [tag, setTag] = useState("");

  useEffect(() => {
    listGames({ q, tag }).then((result) => setGames(result.items));
  }, [q, tag]);

  const tags = Array.from(new Set(games.flatMap((game) => game.tags)));

  return (
    <main className="page">
      <h1>GameWeb</h1>
      <input aria-label="Search games" value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search games" />
      <div>
        <button onClick={() => setTag("")}>All</button>
        {tags.map((name) => <button key={name} onClick={() => setTag(name)}>{name}</button>)}
      </div>
      <section className="grid">{games.map((game) => <GameCard key={game.id} game={game} />)}</section>
    </main>
  );
}
```

- [ ] **Step 3: Implement Detail page**

Replace `frontend/src/pages/GameDetailPage.tsx`:

```tsx
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { GameDetail, getGame } from "../api/games";

export function GameDetailPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);

  useEffect(() => {
    if (id) getGame(id).then(setGame);
  }, [id]);

  if (!game) return <main className="page">Loading...</main>;

  return (
    <main className="page">
      <h1>{game.title}</h1>
      <p>{game.description}</p>
      <p>By {game.author_name}</p>
      <p>{game.tags.join(", ")}</p>
      <p>Plays {game.play_count} · Likes {game.like_count} · Favorites {game.favorite_count}</p>
      <Link className="primary" to={`/play/${game.id}`}>Play</Link>
    </main>
  );
}
```

- [ ] **Step 4: Implement Play page**

Replace `frontend/src/pages/PlayPage.tsx`:

```tsx
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { GameDetail, getGame, recordPlay } from "../api/games";

export function PlayPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);

  useEffect(() => {
    if (!id) return;
    getGame(id).then(setGame);
    recordPlay(id);
  }, [id]);

  if (!game) return <main className="page">Loading...</main>;

  return (
    <main className="page">
      <Link to={`/games/${game.id}`}>Back to detail</Link>
      <h1>{game.title}</h1>
      <iframe title={game.title} className="game-frame" src={game.play_url} sandbox="allow-scripts allow-same-origin" />
    </main>
  );
}
```

- [ ] **Step 5: Implement Create page**

Create `frontend/src/components/TaskProgress.tsx`:

```tsx
import { Link } from "react-router-dom";
import type { GenerationTask } from "../api/generation";

export function TaskProgress({ task }: { task: GenerationTask }) {
  return (
    <section className="card">
      <h2>Generation task</h2>
      <p>Status: {task.status}</p>
      <progress value={task.progress} max={100} />
      <pre>{task.logs}</pre>
      {task.error_message && <p role="alert">{task.error_message}</p>}
      {task.result_game_id && <Link to={`/play/${task.result_game_id}`}>Play generated game</Link>}
    </section>
  );
}
```

Replace `frontend/src/pages/CreatePage.tsx`:

```tsx
import { FormEvent, useState } from "react";
import { createGenerationTask, GenerationTask } from "../api/generation";
import { TaskProgress } from "../components/TaskProgress";

export function CreatePage() {
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [tags, setTags] = useState("Arcade");
  const [task, setTask] = useState<GenerationTask | null>(null);
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!prompt.trim()) {
      setError("Prompt is required.");
      return;
    }
    setError("");
    const result = await createGenerationTask({
      title: title || undefined,
      prompt,
      tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
    });
    setTask(result);
  }

  return (
    <main className="page">
      <h1>Create</h1>
      <form className="form" onSubmit={onSubmit}>
        <input aria-label="Title" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Game title" />
        <textarea aria-label="Prompt" value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="Describe your game idea" />
        <input aria-label="Tags" value={tags} onChange={(event) => setTags(event.target.value)} placeholder="Action, Arcade" />
        {error && <p role="alert">{error}</p>}
        <button className="primary" type="submit">Generate</button>
      </form>
      {task && <TaskProgress task={task} />}
    </main>
  );
}
```

- [ ] **Step 6: Run frontend build**

Run: `cd frontend && npm run build`

Expected: build succeeds.

- [ ] **Step 7: Commit**

```bash
git add frontend/src
git commit -m "feat: add game browsing and generation ui"
```

### Task 12: Automated and Manual Verification

**Files:**
- Create: `frontend/e2e/mvp-flow.spec.ts`
- Modify: `docs/test-design.md`
- Modify: `docs/acceptance-criteria.md`

- [ ] **Step 1: Add E2E smoke test**

Create `frontend/e2e/mvp-flow.spec.ts`:

```ts
import { test, expect } from "@playwright/test";

test("MVP flow shows home, create, and play", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("GameWeb")).toBeVisible();
  await page.getByRole("link", { name: /create/i }).click();
  await expect(page.getByRole("button", { name: /generate/i })).toBeVisible();
});
```

- [ ] **Step 2: Run backend tests**

Run: `cd backend && pytest -v`

Expected: all backend tests pass.

- [ ] **Step 3: Run frontend tests and build**

Run: `cd frontend && npm run build && npm test`

Expected: build and tests pass.

- [ ] **Step 4: Run manual acceptance checklist**

Use `docs/acceptance-criteria.md` and record:

- login/register result
- Home shows at least 3 games
- Play iframe uses `play_url`
- Create publishes a new game

- [ ] **Step 5: Commit**

```bash
git add frontend/e2e docs
git commit -m "test: add MVP verification plan"
```

## 4. Done Definition

The implementation is complete when all conditions are true:

- `docker compose up --build` starts frontend and backend.
- `cd backend && pytest -v` passes.
- `cd frontend && npm run build` passes.
- Home displays at least 3 seeded games.
- Login, register, and logout are usable.
- Play loads generated game content through `play_url` in an iframe.
- Create creates a generation task, writes files into `storage/games/{task_id}`, creates a game row, and exposes it on Home.
- README, acceptance criteria, and test design documents are present.

## 5. Self-Review Notes

- Spec coverage: authentication, Home, Detail, Play, Create, template Agent, storage, seed data, Docker startup, acceptance docs, and tests are each mapped to implementation tasks.
- Scope control: OAuth, cloud object storage, true arbitrary LLM generation, Remix, cost tracking, and production monitoring remain outside MVP implementation.
- Type consistency: task status values are `pending`, `running`, `succeeded`, `failed`; frontend and backend use `play_url`, `manifest_url`, `cover_url`, and `result_game_id` consistently.

## 6. Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-06-18-gameweb-mvp-implementation.md`.

Two execution options:

1. Subagent-Driven (recommended): dispatch a fresh subagent per task, review between tasks, and iterate quickly.
2. Inline Execution: execute tasks in this session using checkpointed batches.
