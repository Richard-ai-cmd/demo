def render_clicker(title: str, prompt: str) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:system-ui;background:#111;color:#fff;text-align:center}}button{{font-size:32px;padding:24px 40px;border:0;border-radius:16px;background:#ffd84d}}</style></head>
<body><h1>{title}</h1><p>{prompt}</p><button id="target">Click</button><p>Score: <span id="score">0</span></p>
<script>let s=0;document.getElementById('target').onclick=()=>document.getElementById('score').textContent=++s;</script>
</body></html>"""
