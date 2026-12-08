# Mason Club client card, silver: brushed metal, the owner's black wordmark, big -5%; QR codes on the back.
# 85.6 x 54 mm card + 2 mm bleed on every side (89.6 x 58 mm); type stays 3.5 mm inside the trim.
import sys;sys.path.insert(0,'/tmp/card4')
from qr import svg
tg,_=svg('https://t.me/themasonclub');tt,_=svg('https://www.tiktok.com/@masonclub1')
TG='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.4 4.2 2.9 11.3c-1.2.5-1.2 1.2 0 1.6l4.7 1.5 1.8 5.5c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.7c.3-1.3-.5-1.8-1.7-1.3ZM9.7 14.2l8.6-7.8c.4-.3-.1-.5-.6-.2L7.1 13l.6 2Z"/></svg>'
TT='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M16.6 3c.4 2.3 1.8 3.8 4.1 4v3.1c-1.5.1-2.9-.4-4.1-1.2v6.3c0 3.5-2.6 5.8-5.9 5.8-3.4 0-5.8-2.5-5.8-5.6 0-3.4 2.9-5.9 6.5-5.5v3.3c-1.7-.4-3.3.6-3.3 2.2 0 1.4 1.1 2.4 2.5 2.4 1.6 0 2.6-1 2.6-3V3h3.4Z"/></svg>'
html=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:89.6mm 58mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#fff}}
body{{font-family:"Inter Display","Inter",sans-serif;-webkit-font-smoothing:antialiased;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.card{{position:relative;width:89.6mm;height:58mm;overflow:hidden;background:#b9b9bd url(metal.png) center/cover;color:#141316;page-break-after:always;break-after:page}}
.card:last-child{{page-break-after:auto;break-after:auto}}
.card .sheen{{position:absolute;inset:0;background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.22) 45%,transparent 58%)}}
.f .wm{{position:absolute;left:6.2mm;top:6.2mm;width:31mm}}
.f .lab{{position:absolute;right:6.2mm;top:6.9mm;font-weight:600;font-size:1.95mm;color:rgba(20,18,22,.75)}}
.f .pct{{position:absolute;left:5.6mm;bottom:4.9mm;font-family:"Archivo Black";font-size:12.4mm;line-height:1;letter-spacing:-.04em;color:#141316;text-shadow:0 .12mm 0 rgba(255,255,255,.45)}}
.f .cap{{position:absolute;right:6.2mm;bottom:6.3mm;text-align:right;font-weight:500;font-size:1.95mm;line-height:1.4;color:rgba(20,18,22,.78)}}
.b .wm{{position:absolute;left:6.2mm;top:6.2mm;width:23mm}}
.b .info{{position:absolute;left:6.2mm;top:16.6mm;width:29mm;font-size:2.1mm;line-height:1.42;color:rgba(20,18,22,.8)}}
.b .info b{{display:block;margin-bottom:1mm;font-weight:800;font-size:2.7mm;color:#141316}}
.b .rule{{position:absolute;left:6.2mm;bottom:6.3mm;width:28mm;font-size:1.9mm;line-height:1.4;color:rgba(20,18,22,.72)}}
.qrs{{position:absolute;right:6.2mm;bottom:5.4mm;display:flex;gap:2.8mm}}
.q{{width:19mm;text-align:center}}
.q .t{{width:19mm;height:19mm;padding:1.3mm;border-radius:1.4mm;background:#fff;box-shadow:0 .15mm .5mm rgba(0,0,0,.18)}}
.q .t svg{{display:block;width:100%;height:100%}}
.q .l{{display:flex;justify-content:center;align-items:center;gap:.8mm;margin-top:1.2mm;font-weight:700;font-size:2mm;color:#141316}}
.q .l svg{{width:2.3mm;height:2.3mm}}
.q small{{display:block;margin-top:.25mm;font-size:1.7mm;color:rgba(20,18,22,.72)}}
</style></head><body>
<div class="card f" id="front"><div class="sheen"></div><img class="wm" src="logo_black.svg" alt="">
 <div class="lab">Картка клієнта</div><div class="pct">−5%</div><div class="cap">на кожне наступне<br>замовлення</div></div>
<div class="card b" id="back"><div class="sheen"></div><img class="wm" src="logo_black.svg" alt="">
 <div class="info"><b>Твоя знижка −5%</b>Замовляй з того ж ніку в Telegram — знижку менеджер врахує сам.</div>
 <div class="rule">Скануй QR, щоб першим бачити нові дропи</div>
 <div class="qrs"><div class="q"><div class="t">{tg}</div><div class="l">{TG}Telegram</div><small>@themasonclub</small></div>
 <div class="q"><div class="t">{tt}</div><div class="l">{TT}TikTok</div><small>@masonclub1</small></div></div></div>
</body></html>'''
open('/tmp/card4/card.html','w').write(html)
