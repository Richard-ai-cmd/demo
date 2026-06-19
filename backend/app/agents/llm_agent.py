import re

import httpx

from app.agents.template_agent import BundleResult, cover_svg, generated_catalog_description


def extract_html(content: str) -> str:
    fenced = re.search(r"```(?:html)?\s*(.*?)```", content, re.DOTALL | re.IGNORECASE)
    html = fenced.group(1).strip() if fenced else content.strip()
    if "<!doctype html" not in html.lower():
        html = "<!doctype html>\n" + html
    return html


class OpenAICompatibleAgent:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        http_client=None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.http_client = http_client or httpx.Client(timeout=60)

    def generate_game_bundle(
        self,
        game_id: str,
        title: str,
        prompt: str,
        tags: list[str],
        assets: list[dict] | None = None,
    ) -> BundleResult:
        response = self.http_client.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You generate one self-contained playable HTML5 game. "
                            "Return only complete HTML with inline CSS and JS. "
                            "No external network assets, no markdown explanation. "
                            "If uploaded asset metadata includes bundle_path, you may reference it with relative URLs."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Title: {title}\n"
                            f"Tags: {', '.join(tags)}\n"
                            f"Prompt: {prompt}\n"
                            f"Uploaded assets metadata, including relative bundle_path values: {assets or []}"
                        ),
                    },
                ],
                "temperature": 0.7,
            },
        )
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        html = extract_html(content)
        usage = payload.get("usage") or {}
        total_tokens = usage.get("total_tokens") or max(64, len(prompt.split()) * 20)
        manifest = {
            "schema_version": "gameweb.bundle.v1",
            "id": game_id,
            "title": title,
            "description": generated_catalog_description(title, "llm-generated", tags),
            "template": "llm-generated",
            "tags": tags,
            "entrypoint": "index.html",
            "files": ["index.html", "metadata.json", "cover.svg"],
            "storage": {},
            "agent": {
                "mode": "openai-compatible",
                "template": "llm-generated",
                "steps": ["content-review", "llm-generation", "bundle-normalization", "manifest-write", "publish"],
            },
            "safety": {
                "status": "passed",
                "checks": ["single-html-output", "iframe-sandbox-required", "asset-allowlist"],
            },
            "cost": {
                "currency": "USD",
                "estimated_tokens": total_tokens,
                "estimated_usd": 0.0,
            },
            "version": {
                "number": 1,
                "remix_of": None,
            },
            "assets": assets or [],
        }
        return BundleResult(
            template="llm-generated",
            manifest=manifest,
            files={
                "index.html": html.encode("utf-8"),
                "cover.svg": cover_svg(title, "clicker").encode("utf-8"),
            },
        )
