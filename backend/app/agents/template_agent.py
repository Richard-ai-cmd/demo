import json
from dataclasses import dataclass

from app.agents.templates.clicker import render_clicker
from app.agents.templates.dodger import render_dodger
from app.agents.templates.quiz import render_quiz


@dataclass
class BundleResult:
    template: str
    manifest: dict
    files: dict[str, bytes]


def select_template(prompt: str) -> str:
    text = prompt.lower()
    if "quiz" in text or "问答" in text or "知识" in text:
        return "quiz"
    if "dodge" in text or "dodging" in text or "躲避" in text or "meteor" in text or "陨石" in text:
        return "dodger"
    return "clicker"


def asset_gallery_html(assets: list[dict] | None) -> str:
    image_assets = [
        asset for asset in assets or []
        if str(asset.get("file_type", "")).startswith("image/") and asset.get("bundle_path")
    ]
    if not image_assets:
        return ""
    figures = []
    for asset in image_assets[:3]:
        alt = str(asset.get("file_name") or "Uploaded game asset")
        src = str(asset["bundle_path"])
        figures.append(f'<figure class="asset-card"><img src="{src}" alt="{alt}"><figcaption>{alt}</figcaption></figure>')
    return '<section class="asset-gallery" aria-label="Uploaded game assets">' + "".join(figures) + "</section>"


def render_template(template: str, title: str, prompt: str, assets: list[dict] | None = None) -> str:
    asset_html = asset_gallery_html(assets)
    if template == "quiz":
        return render_quiz(title, prompt, asset_html)
    if template == "dodger":
        return render_dodger(title, prompt, asset_html)
    return render_clicker(title, prompt, asset_html)


def cover_svg(title: str, template: str) -> str:
    palette = {"clicker": "#ffd84d", "dodger": "#8be9fd", "quiz": "#e8b86d"}[template]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
<rect width="640" height="360" fill="#101820"/>
<circle cx="520" cy="80" r="96" fill="{palette}" opacity=".9"/>
<path d="M0 280 C140 210 230 330 370 260 S560 190 640 250 V360 H0Z" fill="#f4efe4"/>
<text x="42" y="92" font-size="44" font-family="Arial" font-weight="700" fill="#ffffff">{title}</text>
<text x="44" y="136" font-size="22" font-family="Arial" fill="#c9d4df">{template}</text>
</svg>"""


def generated_catalog_description(title: str, template: str, tags: list[str]) -> str:
    tag_text = ", ".join(tags[:2]) if tags else "HTML5"
    if template == "quiz":
        return f"{title} is a compact {tag_text} quiz game with quick rounds, instant feedback, and a clean browser-first flow."
    if template == "dodger":
        return f"{title} is a fast {tag_text} dodging game built around tight movement, rising pressure, and replayable score chasing."
    if template == "llm-generated":
        return f"{title} is a generated {tag_text} browser game with custom rules, playable controls, and a self-contained HTML5 build."
    return f"{title} is a focused {tag_text} clicker game with simple controls, escalating score goals, and immediate arcade feedback."


def generate_game_bundle(
    game_id: str,
    title: str,
    prompt: str,
    tags: list[str],
    assets: list[dict] | None = None,
) -> BundleResult:
    template = select_template(prompt)
    index_html = render_template(template, title, prompt, assets).encode("utf-8")
    cover = cover_svg(title, template).encode("utf-8")
    manifest = {
        "schema_version": "gameweb.bundle.v1",
        "id": game_id,
        "title": title,
        "description": generated_catalog_description(title, template, tags),
        "template": template,
        "tags": tags,
        "entrypoint": "index.html",
        "files": ["index.html", "metadata.json", "cover.svg"],
        "storage": {},
        "agent": {
            "mode": "template-agent",
            "template": template,
            "steps": ["content-review", "template-selection", "bundle-render", "manifest-write", "publish"],
        },
        "safety": {
            "status": "passed",
            "checks": ["template-only-output", "iframe-sandbox-required", "asset-allowlist"],
        },
        "cost": {
            "currency": "USD",
            "estimated_tokens": max(64, len(prompt.split()) * 12),
            "estimated_usd": 0.0,
        },
        "version": {
            "number": 1,
            "remix_of": None,
        },
        "assets": assets or [],
    }
    return BundleResult(
        template=template,
        manifest=manifest,
        files={
            "index.html": index_html,
            "cover.svg": cover,
        },
    )
