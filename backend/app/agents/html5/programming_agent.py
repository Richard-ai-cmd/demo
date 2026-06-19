import html
import json
from dataclasses import dataclass

import httpx

from app.agents.html5.schemas import GameDesignDocument, QAReport
from app.agents.llm_agent import extract_html
from app.agents.template_agent import asset_gallery_html


@dataclass
class ProgrammingResult:
    html: bytes
    template: str
    estimated_tokens: int


class ProgrammingAgent:
    def __init__(
        self,
        provider: str = "mock",
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        http_client=None,
    ) -> None:
        self.provider = provider.lower()
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.http_client = http_client or httpx.Client(timeout=60)

    def build_game(
        self,
        game_id: str,
        gdd: GameDesignDocument,
        prompt: str,
        tags: list[str],
        assets: list[dict] | None = None,
        qa_report: QAReport | None = None,
    ) -> ProgrammingResult:
        if self.provider in {"openai", "openai-compatible"}:
            return self._build_with_openai_compatible(game_id, gdd, prompt, tags, assets, qa_report)
        return self._build_with_template(gdd, prompt, assets, qa_report)

    def _build_with_openai_compatible(
        self,
        game_id: str,
        gdd: GameDesignDocument,
        prompt: str,
        tags: list[str],
        assets: list[dict] | None,
        qa_report: QAReport | None,
    ) -> ProgrammingResult:
        if not self.api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER is openai-compatible")
        repair_context = ""
        if qa_report is not None:
            repair_context = (
                "\nPrevious QA failed. Fix every failed check.\n"
                f"Failed checks: {', '.join(qa_report.failed_checks)}\n"
                f"Repair hints: {'; '.join(qa_report.repair_hints)}"
            )
        response = self.http_client.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are the Programming Agent for GameWeb. Generate exactly one playable "
                            "self-contained HTML5 game in a single index.html file. Use inline CSS and JS only. "
                            "Do not use external scripts, links, fetch, XMLHttpRequest, WebSocket, imports, or remote URLs. "
                            "Relative uploaded asset bundle_path values are allowed in img, audio, and video tags. "
                            "The game must show score feedback and include a visible Restart button plus R key restart. "
                            "Return only complete HTML."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Game id: {game_id}\n"
                            f"Title: {gdd.title}\n"
                            f"Tags: {', '.join(tags)}\n"
                            f"Original prompt: {prompt}\n"
                            f"GDD JSON: {json.dumps(gdd.model_dump(), ensure_ascii=False)}\n"
                            f"Uploaded assets metadata with relative bundle_path values: {json.dumps(assets or [], ensure_ascii=False)}"
                            f"{repair_context}"
                        ),
                    },
                ],
                "temperature": 0.6,
            },
        )
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        usage = payload.get("usage") or {}
        return ProgrammingResult(
            html=extract_html(content).encode("utf-8"),
            template="html5-llm",
            estimated_tokens=usage.get("total_tokens") or max(96, len(prompt.split()) * 24),
        )

    def _build_with_template(
        self,
        gdd: GameDesignDocument,
        prompt: str,
        assets: list[dict] | None,
        qa_report: QAReport | None,
    ) -> ProgrammingResult:
        asset_html = asset_gallery_html(assets)
        if gdd.genre == "quiz":
            html_text = self._render_quiz(gdd, prompt, asset_html)
        elif gdd.genre == "arcade-dodger":
            html_text = self._render_dodger(gdd, prompt, asset_html)
        else:
            html_text = self._render_clicker(gdd, prompt, asset_html)
        repair_tokens = len(qa_report.repair_hints) * 8 if qa_report else 0
        return ProgrammingResult(
            html=html_text.encode("utf-8"),
            template=gdd.genre,
            estimated_tokens=max(96, len(prompt.split()) * 16 + repair_tokens),
        )

    def _render_dodger(self, gdd: GameDesignDocument, prompt: str, asset_html: str = "") -> str:
        title = html.escape(gdd.title)
        prompt_text = html.escape(prompt)
        return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #09111f; color: #f7fbff; font-family: Verdana, sans-serif; }}
    main {{ width: min(92vw, 760px); }}
    h1 {{ margin: 0 0 8px; font-size: 30px; }}
    p {{ color: #b7c7d9; }}
    canvas {{ width: 100%; aspect-ratio: 7 / 4; background: #111f33; border: 2px solid #6be7ff; display: block; }}
    .hud {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 12px 0; }}
    button {{ border: 0; background: #f6d35b; color: #111; font-weight: 700; padding: 10px 14px; cursor: pointer; }}
    .asset-gallery {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 12px 0; }}
    .asset-card {{ margin: 0; padding: 8px; background: #111f33; border: 1px solid #6be7ff; }}
    .asset-card img {{ max-width: 140px; max-height: 100px; object-fit: contain; display: block; }}
    .asset-card figcaption {{ margin-top: 5px; font-size: 12px; color: #b7c7d9; }}
  </style>
</head>
<body>
  <main>
    <h1>{title}</h1>
    <p>{prompt_text}</p>
    {asset_html}
    <div class="hud"><strong>Score: <span id="score">0</span></strong><button id="restart">Restart</button></div>
    <canvas id="game" width="700" height="400" aria-label="Meteor dodge game"></canvas>
  </main>
  <script>
    const canvas = document.getElementById('game');
    const ctx = canvas.getContext('2d');
    const scoreNode = document.getElementById('score');
    const player = {{ x: 330, y: 348, w: 44, h: 24, speed: 8 }};
    const keys = {{}};
    let meteor = {{ x: 120, y: -30, r: 16, speed: 4 }};
    let score = 0;
    let gameOver = false;
    function restartGame() {{
      player.x = 330; meteor = {{ x: Math.random() * 660, y: -30, r: 16, speed: 4 }}; score = 0; gameOver = false; scoreNode.textContent = score;
    }}
    function draw() {{
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#6be7ff'; ctx.fillRect(player.x, player.y, player.w, player.h);
      ctx.fillStyle = '#ff6b6b'; ctx.beginPath(); ctx.arc(meteor.x, meteor.y, meteor.r, 0, Math.PI * 2); ctx.fill();
      if (gameOver) {{ ctx.fillStyle = '#fff'; ctx.font = '28px Verdana'; ctx.fillText('Game over - press R or Restart', 170, 205); }}
    }}
    function loop() {{
      if (!gameOver) {{
        if (keys.ArrowLeft || keys.a) player.x = Math.max(0, player.x - player.speed);
        if (keys.ArrowRight || keys.d) player.x = Math.min(canvas.width - player.w, player.x + player.speed);
        meteor.y += meteor.speed;
        if (meteor.y > canvas.height + meteor.r) {{ meteor.y = -30; meteor.x = Math.random() * 660; score += 1; scoreNode.textContent = score; meteor.speed = Math.min(9, meteor.speed + 0.2); }}
        const hit = meteor.x > player.x && meteor.x < player.x + player.w && meteor.y + meteor.r > player.y && meteor.y - meteor.r < player.y + player.h;
        if (hit) gameOver = true;
      }}
      draw();
      requestAnimationFrame(loop);
    }}
    document.addEventListener('keydown', event => {{ keys[event.key] = true; if (event.key.toLowerCase() === 'r') restartGame(); }});
    document.addEventListener('keyup', event => {{ keys[event.key] = false; }});
    document.getElementById('restart').onclick = restartGame;
    loop();
  </script>
</body>
</html>"""

    def _render_clicker(self, gdd: GameDesignDocument, prompt: str, asset_html: str = "") -> str:
        title = html.escape(gdd.title)
        prompt_text = html.escape(prompt)
        return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #172018; color: #fff8df; font-family: Trebuchet MS, sans-serif; }}
    main {{ text-align: center; width: min(92vw, 620px); }}
    button {{ border: 0; padding: 16px 22px; margin: 8px; background: #f2ca52; color: #151515; font-size: 18px; font-weight: 800; cursor: pointer; }}
    #target {{ min-width: 180px; min-height: 90px; }}
    .asset-gallery {{ display: flex; justify-content: center; flex-wrap: wrap; gap: 10px; margin: 14px 0; }}
    .asset-card {{ margin: 0; padding: 8px; background: #223224; border: 1px solid #f2ca52; }}
    .asset-card img {{ max-width: 140px; max-height: 100px; object-fit: contain; display: block; }}
    .asset-card figcaption {{ margin-top: 5px; font-size: 12px; color: #fff8df; }}
  </style>
</head>
<body>
  <main>
    <h1>{title}</h1>
    <p>{prompt_text}</p>
    {asset_html}
    <p>Score: <span id="score">0</span></p>
    <button id="target">Click Target</button>
    <button id="restart">Restart</button>
  </main>
  <script>
    let score = 0;
    const scoreNode = document.getElementById('score');
    function restartGame() {{ score = 0; scoreNode.textContent = score; }}
    document.getElementById('target').onclick = () => {{ score += 1; scoreNode.textContent = score; }};
    document.getElementById('restart').onclick = restartGame;
    document.addEventListener('keydown', event => {{ if (event.key.toLowerCase() === 'r') restartGame(); }});
  </script>
</body>
</html>"""

    def _render_quiz(self, gdd: GameDesignDocument, prompt: str, asset_html: str = "") -> str:
        title = html.escape(gdd.title)
        prompt_text = html.escape(prompt)
        return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f3efe1; color: #1f2a35; font-family: Georgia, serif; }}
    main {{ width: min(92vw, 720px); }}
    button {{ display: block; width: 100%; margin: 10px 0; padding: 14px; border: 1px solid #1f2a35; background: #fff; cursor: pointer; }}
    #restart {{ background: #1f2a35; color: #fff; }}
    .asset-gallery {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }}
    .asset-card {{ margin: 0; padding: 8px; background: #fff; border: 1px solid #1f2a35; }}
    .asset-card img {{ max-width: 140px; max-height: 100px; object-fit: contain; display: block; }}
    .asset-card figcaption {{ margin-top: 5px; font-size: 12px; }}
  </style>
</head>
<body>
  <main>
    <h1>{title}</h1>
    <p>{prompt_text}</p>
    {asset_html}
    <p>Score: <span id="score">0</span></p>
    <p id="question">Which control restarts the game?</p>
    <button onclick="answer(false)">Escape</button>
    <button onclick="answer(true)">R key</button>
    <button id="restart">Restart</button>
    <p id="result"></p>
  </main>
  <script>
    let score = 0;
    function restartGame() {{ score = 0; document.getElementById('score').textContent = score; document.getElementById('result').textContent = ''; }}
    function answer(ok) {{ if (ok) score += 1; document.getElementById('score').textContent = score; document.getElementById('result').textContent = ok ? 'Correct' : 'Try again'; }}
    document.getElementById('restart').onclick = restartGame;
    document.addEventListener('keydown', event => {{ if (event.key.toLowerCase() === 'r') restartGame(); }});
  </script>
</body>
</html>"""
