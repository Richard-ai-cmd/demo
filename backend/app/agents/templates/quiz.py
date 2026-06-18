def render_quiz(title: str, prompt: str) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:Georgia,serif;background:#f4efe4;color:#1c2331;max-width:720px;margin:40px auto}}button{{margin:8px;padding:12px 18px}}</style></head>
<body><h1>{title}</h1><p>{prompt}</p><p>Which option starts the game?</p>
<button onclick="answer(true)">Start</button><button onclick="answer(false)">Exit</button><p id="result"></p>
<script>function answer(ok){{document.getElementById('result').textContent=ok?'Correct!':'Try again';}}</script>
</body></html>"""
