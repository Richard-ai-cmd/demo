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
    if "dodge" in text or "dodging" in text or "躲避" in text or "meteor" in text or "陨石" in text:
        return "dodger"
    return "clicker"


def render_template(template: str, title: str, prompt: str) -> str:
    if template == "quiz":
        return render_quiz(title, prompt)
    if template == "dodger":
        return render_dodger(title, prompt)
    return render_clicker(title, prompt)


def cover_svg(title: str, template: str) -> str:
    palette = {"clicker": "#ffd84d", "dodger": "#8be9fd", "quiz": "#e8b86d"}[template]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
<rect width="640" height="360" fill="#101820"/>
<circle cx="520" cy="80" r="96" fill="{palette}" opacity=".9"/>
<path d="M0 280 C140 210 230 330 370 260 S560 190 640 250 V360 H0Z" fill="#f4efe4"/>
<text x="42" y="92" font-size="44" font-family="Arial" font-weight="700" fill="#ffffff">{title}</text>
<text x="44" y="136" font-size="22" font-family="Arial" fill="#c9d4df">{template}</text>
</svg>"""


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
    (root / "cover.svg").write_text(cover_svg(title, template), encoding="utf-8")
    base = settings.public_asset_base_url.rstrip("/")
    return BundleResult(
        play_url=f"{base}/games/{game_id}/index.html",
        manifest_url=f"{base}/games/{game_id}/metadata.json",
        cover_url=f"{base}/games/{game_id}/cover.svg",
    )
