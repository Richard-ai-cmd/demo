def render_dodger(title: str, prompt: str, asset_html: str = "") -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{margin:0;background:#07131f;color:#dff7ff;font-family:system-ui;text-align:center}}canvas{{background:#0c2035;border:2px solid #8be9fd}}.asset-gallery{{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin:14px auto;max-width:720px}}.asset-card{{margin:0;padding:10px;background:#0c2035;border:1px solid #8be9fd}}.asset-card img{{max-width:150px;max-height:110px;object-fit:contain;display:block}}.asset-card figcaption{{font-size:12px;color:#dff7ff;margin-top:6px}}</style></head>
<body><h1>{title}</h1><p>{prompt}</p>{asset_html}<canvas id="game" width="560" height="360"></canvas>
<script>
const c=document.getElementById('game'),x=c.getContext('2d');let px=260,ox=40,oy=0,score=0;
document.onkeydown=e=>{{if(e.key==='ArrowLeft')px=Math.max(0,px-24);if(e.key==='ArrowRight')px=Math.min(520,px+24);}};
setInterval(()=>{{x.clearRect(0,0,560,360);oy+=8;if(oy>360){{oy=0;ox=Math.random()*540;score++;}}x.fillStyle='#8be9fd';x.fillRect(px,320,40,20);x.fillStyle='#ff6b6b';x.beginPath();x.arc(ox,oy,12,0,Math.PI*2);x.fill();x.fillStyle='#fff';x.fillText('Score '+score,10,20);}},50);
</script></body></html>"""
