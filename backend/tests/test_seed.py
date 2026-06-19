import json

from app.database import SessionLocal
from app.models import Game, GenerationTask
from app.seed import seed


def test_seed_creates_catalog_games_and_one_published_create_result():
    seed()

    db = SessionLocal()
    try:
        published_games = db.query(Game).filter(Game.status == "published").all()
        generated_games = [game for game in published_games if game.source_task_id]

        assert len(published_games) >= 3
        assert generated_games

        generated_game = generated_games[0]
        task = db.get(GenerationTask, generated_game.source_task_id)
        assert task is not None
        assert task.status == "succeeded"
        assert task.progress == 100
        assert task.result_game_id == generated_game.id
        assert json.loads(task.artifact_manifest)["schema_version"] == "gameweb.bundle.v1"
    finally:
        db.close()
