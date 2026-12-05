import sys;sys.path.insert(0,'/tmp/card')
from qr import svg
tg,_=svg('https://t.me/themasonclub');tt,_=svg('https://www.tiktok.com/@masonclub1')
TG='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.4 4.2 2.9 11.3c-1.2.5-1.2 1.2 0 1.6l4.7 1.5 1.8 5.5c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.7c.3-1.3-.5-1.8-1.7-1.3ZM9.7 14.2l8.6-7.8c.4-.3-.1-.5-.6-.2L7.1 13l.6 2Z"/></svg>'
TT='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M16.6 3c.4 2.3 1.8 3.8 4.1 4v3.1c-1.5.1-2.9-.4-4.1-1.2v6.3c0 3.5-2.6 5.8-5.9 5.8-3.4 0-5.8-2.5-5.8-5.6 0-3.4 2.9-5.9 6.5-5.5v3.3c-1.7-.4-3.3.6-3.3 2.2 0 1.4 1.1 2.4 2.5 2.4 1.6 0 2.6-1 2.6-3V3h3.4Z"/></svg>'
html=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:89.6mm 58mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#000}}
body{{font-family:"DM Sans","Inter",sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.card{{position:relative;width:89.6mm;height:58mm;overflow:hidden;background:#09080b;color:#f3f1f5;page-break-after:always;break-after:page}}
.card:last-child{{page-break-after:auto;break-after:auto}}
/* trim = 2mm in from every edge; keep text 3mm inside the trim */
.f .art{{position:absolute;right:2.4mm;top:2.6mm;width:53mm;height:53mm;background:url(logo_hero.webp) center/contain no-repeat;
 -webkit-mask:linear-gradient(90deg,transparent 0,#000 11mm);mask:linear-gradient(90deg,transparent 0,#000 11mm)}}
.f .glow{{position:absolute;left:-10mm;bottom:-24mm;width:60mm;height:50mm;border-radius:50%;background:radial-gradient(closest-side,rgba(220,166,184,.22),transparent)}}
.f .txt{{position:absolute;left:5.5mm;top:5.5mm;bottom:5.5mm;width:31mm;display:flex;flex-direction:column}}
.lab{{font-weight:700;font-size:2.15mm;letter-spacing:.12em;text-transform:uppercase;color:#dca6b8}}
.big{{margin-top:auto;font-family:"Archivo Black",sans-serif;font-size:13mm;line-height:.86;letter-spacing:-.04em;
 background:linear-gradient(175deg,#fff 0%,#e9e6ec 38%,#8f8a96 62%,#f3f1f5 80%,#b9b4bf 100%);-webkit-background-clip:text;background-clip:text;color:transparent}}
.sub{{margin-top:2.2mm;font-size:2.35mm;line-height:1.3;color:#cfcad5;font-weight:500}}
.b .grain{{position:absolute;inset:0;background:url(grain.webp);background-size:16mm;opacity:.35;mix-blend-mode:overlay}}
.b .wm{{position:absolute;left:5.5mm;top:5.3mm;width:27mm}}
.b .pc{{position:absolute;right:5.5mm;top:5.6mm;padding:.9mm 2.2mm;border:.25mm solid rgba(220,166,184,.6);border-radius:3mm;font-family:"Archivo Black";font-size:2.6mm;color:#dca6b8}}
.b .info{{position:absolute;left:5.5mm;top:17mm;width:29mm;font-size:2.15mm;line-height:1.38;color:#cfcad5}}
.b .info b{{display:block;margin-bottom:1.2mm;font-size:2.5mm;color:#fff}}
.b .nick{{position:absolute;left:5.5mm;bottom:6mm;width:29mm;padding-top:4.2mm;border-bottom:.2mm solid rgba(255,255,255,.45);font-size:1.9mm;color:#8d8894}}
.b .nick span{{position:absolute;left:0;top:0}}
.qrs{{position:absolute;right:5.5mm;bottom:5.2mm;display:flex;gap:3.2mm}}
.q{{width:19.5mm;text-align:center}}
.q .t{{width:19.5mm;height:19.5mm;padding:1.5mm;border-radius:2.4mm;background:#f3f1f5}}
.q .t svg{{display:block;width:100%;height:100%}}
.q .l{{display:flex;justify-content:center;align-items:center;gap:.8mm;margin-top:1.3mm;font-weight:700;font-size:2.05mm;color:#fff}}
.q .l svg{{width:2.4mm;height:2.4mm}}
.q small{{display:block;margin-top:.3mm;font-size:1.75mm;color:#a9a4b0}}
</style></head><body>
<div class="card f" id="front"><div class="glow"></div><div class="art"></div>
 <div class="txt"><div class="lab">Картка клієнта</div><div class="big">−5%</div><div class="sub">на кожне наступне<br>замовлення в Mason Club</div></div></div>
<div class="card b" id="back"><div class="grain"></div><img class="wm" src="logo.webp" alt=""><div class="pc">−5%</div>
 <div class="info"><b>Як це працює</b>Замовляй з того ж ніку в Telegram — менеджер сам врахує знижку.<br><br>Скануй QR, щоб першим бачити дропи.</div>
 <div class="nick"><span>Твій нік у Telegram</span>@</div>
 <div class="qrs"><div class="q"><div class="t">{tg}</div><div class="l">{TG}Telegram</div><small>@themasonclub</small></div>
 <div class="q"><div class="t">{tt}</div><div class="l">{TT}TikTok</div><small>@masonclub1</small></div></div></div>
</body></html>'''
open('/tmp/card/card.html','w').write(html)
