from datetime import datetime
import json

from app.agents.template_agent import generate_game_bundle
from app.database import Base, SessionLocal, engine
from app.models import Game, GenerationTask, Tag, User
from app.services.auth_service import hash_password
from app.storage.object_storage import ObjectStorage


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
        ("Star Clicker", "Click stars as fast as possible.", ["Arcade", "Casual"], False),
        ("Meteor Dodge", "Dodge falling meteors.", ["Action"], True),
        ("Knowledge Quiz", "Answer quick quiz questions.", ["Quiz"], False),
    ]
    for title, prompt, tag_names, from_create_flow in samples:
        game_id = title.lower().replace(" ", "-")
        bundle = generate_game_bundle(game_id, title, prompt, tag_names)
        artifact = ObjectStorage().publish_game_bundle(game_id, bundle)
        task = None
        if from_create_flow:
            task = GenerationTask(
                user=user,
                prompt=prompt,
                title=title,
                input_tags=json.dumps(tag_names),
                input_asset_ids="[]",
                status="succeeded",
                progress=100,
                logs=json.dumps(
                    [
                        {"agent": "Orchestrator", "phase": "queued", "status": "completed", "message": "Task queued"},
                        {"agent": "Design Agent", "phase": "design", "status": "completed", "message": "Design prepared"},
                        {"agent": "Programming Agent", "phase": "programming", "status": "completed", "message": "Programming completed"},
                        {"agent": "QA Agent", "phase": "qa", "status": "completed", "message": "QA completed"},
                        {"agent": "Storage Agent", "phase": "storage", "status": "completed", "message": "Artifact stored"},
                        {"agent": "Orchestrator", "phase": "publish", "status": "completed", "message": "Game published"},
                    ]
                ),
                artifact_manifest=json.dumps(artifact.manifest, ensure_ascii=False),
            )
            db.add(task)
            db.flush()
        game = Game(
            title=title,
            slug=title.lower().replace(" ", "-"),
            description=bundle.manifest.get("description", prompt),
            author=user,
            cover_url=artifact.cover_url,
            play_url=artifact.play_url,
            manifest_url=artifact.manifest_url,
            status="published",
            source_task_id=task.id if task else None,
            published_at=datetime.utcnow(),
        )
        game.tags.extend([tag for tag in tags if tag.name in tag_names])
        db.add(game)
        db.flush()
        if task:
            task.result_game_id = game.id
    db.commit()
    db.close()


if __name__ == "__main__":
    seed()
