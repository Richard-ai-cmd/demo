from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.agents.game_generator import build_game_bundle
from app.database import SessionLocal
from app.models import Favorite, Game, GenerationTask, Like, Tag, UploadedAsset, User
from app.storage.object_storage import ObjectStorage


generation_executor = ThreadPoolExecutor(max_workers=2)


def slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-") or "generated-game"


def catalog_description_from_manifest(manifest: dict, title: str) -> str:
    description = manifest.get("description")
    if isinstance(description, str) and description.strip():
        return description.strip()
    gdd = manifest.get("gdd")
    if isinstance(gdd, dict):
        core_loop = str(gdd.get("core_loop") or "").strip()
        genre = str(gdd.get("genre") or "HTML5").strip()
        if core_loop:
            return f"{title} is a generated {genre} game where {core_loop[0].lower()}{core_loop[1:]}"
    template = str(manifest.get("template") or manifest.get("agent", {}).get("template") or "HTML5")
    return f"{title} is a generated {template} browser game with a playable HTML5 build."


def safe_bundle_asset_path(file_name: str, used_paths: set[str]) -> str:
    safe_name = Path((file_name or "asset.bin").split("/")[-1].split("\\")[-1]).name or "asset.bin"
    candidate = f"assets/{safe_name}"
    if candidate not in used_paths:
        used_paths.add(candidate)
        return candidate
    stem = Path(safe_name).stem or "asset"
    suffix = Path(safe_name).suffix
    index = 2
    while True:
        candidate = f"assets/{stem}-{index}{suffix}"
        if candidate not in used_paths:
            used_paths.add(candidate)
            return candidate
        index += 1


def read_uploaded_asset_content(asset: UploadedAsset) -> bytes | None:
    return ObjectStorage().read_object(asset.storage_path)


def parse_json_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def agent_log(agent: str, phase: str, status: str, message: str, detail: str | None = None) -> dict[str, str]:
    entry = {
        "agent": agent,
        "phase": phase,
        "status": status,
        "message": message,
    }
    if detail:
        entry["detail"] = detail
    return entry


def dump_logs(logs: list[dict[str, str]]) -> str:
    return json.dumps(logs, ensure_ascii=False)


def parse_manifest(value: str | None) -> dict:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def artifact_keys_from_manifest(manifest: dict) -> set[str]:
    storage = manifest.get("storage") if isinstance(manifest, dict) else None
    objects = storage.get("objects") if isinstance(storage, dict) else None
    if not isinstance(objects, dict):
        return set()
    keys: set[str] = set()
    for object_info in objects.values():
        if isinstance(object_info, dict):
            key = object_info.get("key")
            if isinstance(key, str) and key.strip():
                keys.add(key.strip())
    return keys


def delete_generation_artifacts(task: GenerationTask, storage: ObjectStorage | None = None) -> None:
    object_storage = storage or ObjectStorage()
    for key in artifact_keys_from_manifest(parse_manifest(task.artifact_manifest)):
        object_storage.delete_object(key)
    object_storage.delete_prefix(f"games/{task.id}/")


def delete_generated_game_rows(db: Session, game: Game) -> None:
    db.query(Like).filter(Like.game_id == game.id).delete(synchronize_session=False)
    db.query(Favorite).filter(Favorite.game_id == game.id).delete(synchronize_session=False)
    game.tags.clear()
    db.delete(game)


def delete_generation_task_history(db: Session, task: GenerationTask) -> None:
    result_game = db.get(Game, task.result_game_id) if task.result_game_id else None
    if result_game is None:
        result_game = db.query(Game).filter(Game.source_task_id == task.id).first()
    delete_generation_artifacts(task)
    if result_game is not None:
        delete_generated_game_rows(db, result_game)
    db.delete(task)
    db.commit()


def create_generation_task(
    db: Session,
    user: User,
    prompt: str,
    title: str | None,
    tags: list[str],
    asset_ids: list[str] | None = None,
) -> GenerationTask:
    clean_tags = [tag.strip() for tag in tags if tag.strip()]
    clean_asset_ids = [str(asset_id) for asset_id in asset_ids or [] if str(asset_id).strip()]
    task = GenerationTask(
        user=user,
        prompt=prompt,
        title=(title or "Generated Game").strip() or "Generated Game",
        input_tags=json.dumps(clean_tags),
        input_asset_ids=json.dumps(clean_asset_ids),
        status="running",
        progress=10,
        logs=dump_logs([agent_log("Orchestrator", "queued", "running", "Task queued")]),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def enqueue_generation_task(task_id: str) -> None:
    generation_executor.submit(run_generation_task, task_id)


def run_generation_task(task_id: str) -> None:
    db = SessionLocal()
    try:
        task = db.get(GenerationTask, task_id)
        if task is None:
            return
        user = db.get(User, task.user_id)
        if user is None:
            raise ValueError("Task owner not found")
        prompt = task.prompt
        game_title = (task.title or "Generated Game").strip() or "Generated Game"
        tags = parse_json_list(task.input_tags)
        asset_ids = parse_json_list(task.input_asset_ids)
        logs = [agent_log("Orchestrator", "queued", "completed", "Task queued")]
        task.progress = 25
        logs.append(
            agent_log(
                "Asset Agent",
                "assets",
                "running",
                "Assets prepared",
                f"{len(asset_ids)} uploaded asset references",
            )
        )
        task.logs = dump_logs(logs)
        db.commit()
        attached_assets = []
        asset_files: dict[str, bytes] = {}
        used_asset_paths: set[str] = set()
        for asset_id in asset_ids or []:
            asset = db.get(UploadedAsset, asset_id)
            if asset and asset.user_id == user.id:
                asset.task_id = task.id
                bundle_path = safe_bundle_asset_path(asset.file_name, used_asset_paths)
                content = read_uploaded_asset_content(asset)
                if content is not None:
                    asset_files[bundle_path] = content
                attached_assets.append(
                    {
                        "id": asset.id,
                        "file_name": asset.file_name,
                        "file_type": asset.file_type,
                        "file_url": asset.file_url,
                        "bundle_path": bundle_path,
                    }
                )
        logs[-1] = agent_log(
            "Asset Agent",
            "assets",
            "completed",
            "Assets prepared",
            f"{len(attached_assets)} assets attached",
        )
        logs.append(agent_log("Design Agent", "design", "completed", "Design prepared", "GDD JSON planned"))
        logs.append(agent_log("Programming Agent", "programming", "running", "Programming started"))
        task.logs = dump_logs(logs)
        task.progress = 55
        db.commit()
        bundle = build_game_bundle(task.id, game_title, prompt, tags, attached_assets)
        bundle.files.update(asset_files)
        manifest = bundle.manifest
        agent_meta = manifest.get("agent") if isinstance(manifest, dict) else {}
        repair_attempts = agent_meta.get("repair_attempts") if isinstance(agent_meta, dict) else None
        qa = manifest.get("qa") if isinstance(manifest, dict) else {}
        qa_passed = qa.get("passed") if isinstance(qa, dict) else None
        qa_checks = qa.get("checks") if isinstance(qa, dict) else []
        programming_detail = f"{bundle.template} bundle"
        if isinstance(repair_attempts, int) and repair_attempts > 0:
            programming_detail = f"{programming_detail}, {repair_attempts} repair attempt{'s' if repair_attempts != 1 else ''}"
        logs[-1] = agent_log(
            "Programming Agent",
            "programming",
            "completed",
            "Programming completed",
            programming_detail,
        )
        logs.append(
            agent_log(
                "QA Agent",
                "qa",
                "completed" if qa_passed is not False else "failed",
                "QA completed",
                f"{len(qa_checks) if isinstance(qa_checks, list) else 0} static checks",
            )
        )
        if isinstance(repair_attempts, int) and repair_attempts > 0:
            logs.append(
                agent_log(
                    "Orchestrator",
                    "repair",
                    "completed",
                    "Repair loop completed",
                    f"{repair_attempts} repair attempt{'s' if repair_attempts != 1 else ''}",
                )
            )
        logs.append(agent_log("Orchestrator", "bundle", "completed", "Game bundle generated"))
        task.progress = 75
        task.logs = dump_logs(logs)
        db.commit()
        artifact = ObjectStorage().publish_game_bundle(task.id, bundle)
        logs.append(
            agent_log(
                "Storage Agent",
                "storage",
                "completed",
                "Artifact stored",
                f"{len(artifact.manifest.get('storage', {}).get('objects', {}))} objects stored",
            )
        )
        game = Game(
            title=game_title,
            slug=f"{slugify(game_title)}-{task.id[:8]}",
            description=catalog_description_from_manifest(artifact.manifest, game_title),
            author=user,
            cover_url=artifact.cover_url,
            play_url=artifact.play_url,
            manifest_url=artifact.manifest_url,
            status="draft",
            source_task_id=task.id,
            published_at=None,
        )
        for tag_name in tags:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if tag is None:
                tag = Tag(name=tag_name)
            game.tags.append(tag)
        db.add(game)
        db.flush()
        task.status = "succeeded"
        task.progress = 100
        task.result_game_id = game.id
        task.artifact_manifest = json.dumps(artifact.manifest, ensure_ascii=False)
        if attached_assets:
            logs.append(
                agent_log(
                    "Asset Agent",
                    "assets",
                    "completed",
                    f"Assets attached: {', '.join(asset['file_name'] for asset in attached_assets)}",
                )
            )
        logs.append(agent_log("Orchestrator", "draft", "completed", "Draft saved", f"Game {game.id} saved as draft"))
        task.logs = dump_logs(logs)
        db.commit()
        db.refresh(task)
    except Exception as exc:
        task = db.get(GenerationTask, task_id)
        if task is None:
            return
        task.status = "failed"
        task.progress = max(task.progress, 95)
        task.error_message = str(exc)
        task.artifact_manifest = json.dumps({"schema_version": "gameweb.bundle.v1", "error": str(exc)})
        task.logs = dump_logs(
            [
                agent_log("Orchestrator", "queued", "completed", "Task queued"),
                agent_log("Orchestrator", "failed", "failed", "Generation failed", str(exc)),
            ]
        )
        db.commit()
    finally:
        db.close()
