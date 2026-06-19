from pathlib import Path

from sqlalchemy import Engine, StaticPool, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine_kwargs = {"connect_args": connect_args}
if settings.database_url == "sqlite:///:memory:":
    engine_kwargs["poolclass"] = StaticPool
elif settings.database_url.startswith("sqlite:///"):
    sqlite_path = settings.database_url.replace("sqlite:///", "", 1)
    Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(settings.database_url, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_schema_compatibility(target_engine: Engine = engine) -> None:
    if target_engine.dialect.name != "sqlite":
        return

    inspector = inspect(target_engine)
    if "generation_tasks" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("generation_tasks")}
    statements = []
    if "artifact_manifest" not in columns:
        statements.append("ALTER TABLE generation_tasks ADD COLUMN artifact_manifest TEXT NOT NULL DEFAULT '{}'")
    if "title" not in columns:
        statements.append("ALTER TABLE generation_tasks ADD COLUMN title VARCHAR")
    if "input_tags" not in columns:
        statements.append("ALTER TABLE generation_tasks ADD COLUMN input_tags TEXT NOT NULL DEFAULT '[]'")
    if "input_asset_ids" not in columns:
        statements.append("ALTER TABLE generation_tasks ADD COLUMN input_asset_ids TEXT NOT NULL DEFAULT '[]'")
    if not statements:
        return

    with target_engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
