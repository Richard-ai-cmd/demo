from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine, ensure_sqlite_schema_compatibility
from app.routers import assets, auth, games, generation


def create_app() -> FastAPI:
    Path(settings.storage_root).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema_compatibility(engine)
    app = FastAPI(title="GameWeb MVP")
    frontend_origins = sorted({settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"})
    app.add_middleware(
        CORSMiddleware,
        allow_origins=frontend_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/assets", StaticFiles(directory=settings.storage_root), name="assets")
    app.include_router(auth.router)
    app.include_router(games.router)
    app.include_router(generation.router)
    app.include_router(assets.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
