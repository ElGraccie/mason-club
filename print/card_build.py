# Mason Club client card, white: the black wordmark from the site header, red -5% badge, QR codes on the back.
# 85.6 x 54 mm card + 2 mm bleed on every side (89.6 x 58 mm); type stays 3.5 mm inside the trim.
import sys;sys.path.insert(0,'/tmp/card3')
from qr import svg
tg,_=svg('https://t.me/themasonclub');tt,_=svg('https://www.tiktok.com/@masonclub1')
TG='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.4 4.2 2.9 11.3c-1.2.5-1.2 1.2 0 1.6l4.7 1.5 1.8 5.5c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.7c.3-1.3-.5-1.8-1.7-1.3ZM9.7 14.2l8.6-7.8c.4-.3-.1-.5-.6-.2L7.1 13l.6 2Z"/></svg>'
TT='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M16.6 3c.4 2.3 1.8 3.8 4.1 4v3.1c-1.5.1-2.9-.4-4.1-1.2v6.3c0 3.5-2.6 5.8-5.9 5.8-3.4 0-5.8-2.5-5.8-5.6 0-3.4 2.9-5.9 6.5-5.5v3.3c-1.7-.4-3.3.6-3.3 2.2 0 1.4 1.1 2.4 2.5 2.4 1.6 0 2.6-1 2.6-3V3h3.4Z"/></svg>'
html=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:89.6mm 58mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#fff}}
body{{font-family:"Inter Display","Inter",sans-serif;-webkit-font-smoothing:antialiased;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.card{{position:relative;width:89.6mm;height:58mm;overflow:hidden;background:#fff;color:#111;page-break-after:always;break-after:page}}
.card:last-child{{page-break-after:auto;break-after:auto}}
.f .wm{{position:absolute;left:50%;top:12.4mm;width:60mm;transform:translateX(-50%)}}
.f .line{{position:absolute;left:5.5mm;right:5.5mm;bottom:17.4mm;height:.25mm;background:#111}}
.f .who{{position:absolute;left:5.5mm;bottom:6.2mm;line-height:1.3}}
.f .who b{{display:block;font-weight:800;font-size:2.75mm;letter-spacing:.01em;text-transform:uppercase}}
.f .who span{{display:block;margin-top:.55mm;font-weight:500;font-size:2.2mm;color:#5d5d62}}
.f .pct{{position:absolute;right:5.5mm;bottom:5.6mm;padding:1.1mm 2.1mm 1.2mm;background:#e1251b;color:#fff;font-family:"Archivo Black";font-size:6.6mm;line-height:1;letter-spacing:-.02em}}
.b .wm{{position:absolute;left:5.5mm;top:5.6mm;width:24mm}}
.b .info{{position:absolute;left:5.5mm;top:17.2mm;width:29.5mm;font-size:2.15mm;line-height:1.42;color:#4a4a4f}}
.b .info b{{display:block;margin-bottom:1.1mm;font-weight:800;font-size:2.7mm;color:#111;text-transform:uppercase}}
.b .info b i{{font-style:normal;color:#e1251b}}
.b .rule{{position:absolute;left:5.5mm;bottom:6.2mm;width:29mm;font-size:1.95mm;line-height:1.4;color:#6b6b70}}
.qrs{{position:absolute;right:5.5mm;bottom:5.4mm;display:flex;gap:3mm}}
.q{{width:19.5mm;text-align:center}}
.q .t{{width:19.5mm;height:19.5mm;padding:1.3mm;border:.25mm solid #111;background:#fff}}
.q .t svg{{display:block;width:100%;height:100%}}
.q .l{{display:flex;justify-content:center;align-items:center;gap:.8mm;margin-top:1.3mm;font-weight:800;font-size:2.05mm;text-transform:uppercase}}
.q .l svg{{width:2.4mm;height:2.4mm}}
.q small{{display:block;margin-top:.3mm;font-size:1.75mm;color:#6b6b70}}
</style></head><body>
<div class="card f" id="front"><img class="wm" src="logo_black.svg" alt=""><div class="line"></div>
 <div class="who"><b>Картка клієнта</b><span>на кожне наступне замовлення</span></div><div class="pct">−5%</div></div>
<div class="card b" id="back"><img class="wm" src="logo_black.svg" alt="">
 <div class="info"><b>Твоя знижка <i>−5%</i></b>Замовляй з того ж ніку в Telegram — знижку менеджер врахує сам.</div>
 <div class="rule">Скануй QR, щоб першим бачити нові дропи</div>
 <div class="qrs"><div class="q"><div class="t">{tg}</div><div class="l">{TG}Telegram</div><small>@themasonclub</small></div>
 <div class="q"><div class="t">{tt}</div><div class="l">{TT}TikTok</div><small>@masonclub1</small></div></div></div>
</body></html>'''
open('/tmp/card3/card.html','w').write(html)
