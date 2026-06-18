import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.agents.template_agent import generate_game_bundle
from app.config import settings
from app.models import Game, GenerationTask, Tag, UploadedAsset, User


def slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-") or "generated-game"


def create_generation_task(
    db: Session,
    user: User,
    prompt: str,
    title: str | None,
    tags: list[str],
    asset_ids: list[str] | None = None,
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
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if tag is None:
                tag = Tag(name=tag_name)
            game.tags.append(tag)
        db.add(game)
        db.flush()
        attached_assets = []
        for asset_id in asset_ids or []:
            asset = db.get(UploadedAsset, asset_id)
            if asset and asset.user_id == user.id:
                asset.task_id = task.id
                attached_assets.append(asset.file_name)
        task.status = "succeeded"
        task.progress = 100
        task.result_game_id = game.id
        logs = ["Task created", "Template selected", "Bundle generated"]
        if attached_assets:
            logs.append(f"Assets attached: {', '.join(attached_assets)}")
        logs.append("Game published")
        task.logs = json.dumps(logs)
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
