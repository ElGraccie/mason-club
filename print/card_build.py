import sys;sys.path.insert(0,'/tmp/card2')
from qr import svg
tg,_=svg('https://t.me/themasonclub');tt,_=svg('https://www.tiktok.com/@masonclub1')
TG='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.4 4.2 2.9 11.3c-1.2.5-1.2 1.2 0 1.6l4.7 1.5 1.8 5.5c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.7c.3-1.3-.5-1.8-1.7-1.3ZM9.7 14.2l8.6-7.8c.4-.3-.1-.5-.6-.2L7.1 13l.6 2Z"/></svg>'
TT='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M16.6 3c.4 2.3 1.8 3.8 4.1 4v3.1c-1.5.1-2.9-.4-4.1-1.2v6.3c0 3.5-2.6 5.8-5.9 5.8-3.4 0-5.8-2.5-5.8-5.6 0-3.4 2.9-5.9 6.5-5.5v3.3c-1.7-.4-3.3.6-3.3 2.2 0 1.4 1.1 2.4 2.5 2.4 1.6 0 2.6-1 2.6-3V3h3.4Z"/></svg>'
html=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:89.6mm 58mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#000}}
body{{font-family:"Inter Display","Inter",sans-serif;-webkit-font-smoothing:antialiased;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
/* 2 mm bleed on every side; type keeps 3.5 mm inside the trim */
.card{{position:relative;width:89.6mm;height:58mm;overflow:hidden;background:#07060a;color:#f3f1f5;page-break-after:always;break-after:page}}
.card:last-child{{page-break-after:auto;break-after:auto}}
.f .art{{position:absolute;left:50%;top:45%;width:79mm;height:79mm;transform:translate(-50%,-50%);background:url(logo_hero.webp) center/contain no-repeat}}
.f .edge{{position:absolute;inset:0;background:radial-gradient(80% 78% at 50% 44%,transparent 58%,rgba(5,4,7,.7) 100%)}}
.f .band{{position:absolute;left:0;right:0;bottom:0;height:24mm;background:linear-gradient(180deg,rgba(7,6,10,0),rgba(7,6,10,.78) 52%,rgba(7,6,10,.94))}}
.f .who{{position:absolute;left:5.5mm;bottom:5.9mm;font-size:2.2mm;line-height:1.35}}
.f .who b{{display:block;font-weight:600;font-size:2.55mm;letter-spacing:.01em;color:#fff}}
.f .who span{{display:block;margin-top:.5mm;font-size:2.2mm;color:rgba(255,255,255,.72)}}
.f .pct{{position:absolute;right:5.4mm;bottom:5.1mm;font-family:"Archivo Black";font-size:8.6mm;line-height:1;letter-spacing:-.035em;
 background:linear-gradient(180deg,#fff 0%,#ebe9ef 38%,#8f8a96 60%,#f6f4f8 80%,#bcb8c1 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.b .grain{{position:absolute;inset:0;background:url(grain.webp);background-size:16mm;opacity:.35;mix-blend-mode:overlay}}
.b .wm{{position:absolute;left:5.5mm;top:5.3mm;width:25mm}}
.b .info{{position:absolute;left:5.5mm;top:17.5mm;width:29mm;font-size:2.15mm;line-height:1.42;color:#c9c4cf}}
.b .info b{{display:block;margin-bottom:1.1mm;font-weight:600;font-size:2.55mm;color:#fff}}
.b .rule{{position:absolute;left:5.5mm;bottom:6.4mm;width:29mm;font-size:1.95mm;line-height:1.4;color:#8d8894}}
.qrs{{position:absolute;right:5.5mm;bottom:5.2mm;display:flex;gap:3.2mm}}
.q{{width:19.5mm;text-align:center}}
.q .t{{width:19.5mm;height:19.5mm;padding:1.5mm;border-radius:2.4mm;background:#f3f1f5}}
.q .t svg{{display:block;width:100%;height:100%}}
.q .l{{display:flex;justify-content:center;align-items:center;gap:.8mm;margin-top:1.3mm;font-weight:600;font-size:2.05mm;color:#fff}}
.q .l svg{{width:2.4mm;height:2.4mm}}
.q small{{display:block;margin-top:.3mm;font-size:1.75mm;color:#a9a4b0}}
</style></head><body>
<div class="card f" id="front"><div class="art"></div><div class="edge"></div><div class="band"></div>
 <div class="who"><b>Картка клієнта</b><span>на кожне наступне замовлення</span></div><div class="pct">−5%</div></div>
<div class="card b" id="back"><div class="grain"></div><img class="wm" src="logo.webp" alt="">
 <div class="info"><b>Твоя знижка −5%</b>Замовляй з того ж ніку в Telegram — знижку менеджер врахує сам.</div>
 <div class="rule">Скануй QR, щоб першим бачити нові дропи</div>
 <div class="qrs"><div class="q"><div class="t">{tg}</div><div class="l">{TG}Telegram</div><small>@themasonclub</small></div>
 <div class="q"><div class="t">{tt}</div><div class="l">{TT}TikTok</div><small>@masonclub1</small></div></div></div>
</body></html>'''
open('/tmp/card2/card.html','w').write(html)
