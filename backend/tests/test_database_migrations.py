from sqlalchemy import inspect, text

from app.database import ensure_sqlite_schema_compatibility, engine


def test_legacy_generation_tasks_table_gets_artifact_manifest_column():
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE generation_tasks"))
        connection.execute(
            text(
                """
                CREATE TABLE generation_tasks (
                    id VARCHAR PRIMARY KEY,
                    user_id VARCHAR NOT NULL,
                    prompt TEXT NOT NULL,
                    status VARCHAR NOT NULL,
                    progress INTEGER NOT NULL,
                    logs TEXT NOT NULL,
                    result_game_id VARCHAR,
                    error_message TEXT,
                    created_at DATETIME,
                    updated_at DATETIME
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO generation_tasks (
                    id, user_id, prompt, status, progress, logs, created_at, updated_at
                ) VALUES (
                    'task-legacy', 'user-1', 'legacy prompt', 'succeeded', 100, '[]',
                    '2026-06-18 10:00:00', '2026-06-18 10:00:00'
                )
                """
            )
        )

    ensure_sqlite_schema_compatibility(engine)

    columns = {column["name"] for column in inspect(engine).get_columns("generation_tasks")}
    assert "artifact_manifest" in columns

    with engine.begin() as connection:
        manifest = connection.execute(
            text("SELECT artifact_manifest FROM generation_tasks WHERE id = 'task-legacy'")
        ).scalar_one()

    assert manifest == "{}"
