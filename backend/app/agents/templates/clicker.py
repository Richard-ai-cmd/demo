def render_clicker(title: str, prompt: str, asset_html: str = "") -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:system-ui;background:#111;color:#fff;text-align:center}}button{{font-size:32px;padding:24px 40px;border:0;border-radius:16px;background:#ffd84d}}.asset-gallery{{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin:18px auto;max-width:720px}}.asset-card{{margin:0;padding:10px;background:#1d1d1d;border:1px solid #444}}.asset-card img{{max-width:160px;max-height:120px;object-fit:contain;display:block}}.asset-card figcaption{{font-size:12px;color:#ddd;margin-top:6px}}</style></head>
<body><h1>{title}</h1><p>{prompt}</p>{asset_html}<button id="target">Click</button><p>Score: <span id="score">0</span></p>
<script>let s=0;document.getElementById('target').onclick=()=>document.getElementById('score').textContent=++s;</script>
</body></html>"""
