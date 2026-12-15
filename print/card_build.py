# Mason Club client card — black with red light (variant «В», Dec 2026), white wordmark, big −5%; QR codes on the back.
# Writes: assets/card.webp + assets/card_b.webp (site, 1040×656, trimmed) and print files with 2 mm bleed:
#   print/mason-club-karta-druk.pdf, print/mason-club-karta-lytse-600dpi.png, print/mason-club-karta-zvorot-600dpi.png
# Run from the repo root: python3 print/card_build.py   (needs playwright + Manrope installed)
# The QR blocks stay where the site's clickable spots are (.vc-qr: top 47.5%, left 47.4% / 72.9%).
import os,sys,io
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(R,'print'))
from card_qr import svg
from PIL import Image
from playwright.sync_api import sync_playwright
tg,_=svg('https://t.me/themasonclub');tt,_=svg('https://www.tiktok.com/@masonclub1')
TG='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.4 4.2 2.9 11.3c-1.2.5-1.2 1.2 0 1.6l4.7 1.5 1.8 5.5c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.8 3.5c.9.5 1.5.2 1.7-.8l3.1-14.7c.3-1.3-.5-1.8-1.7-1.3ZM9.7 14.2l8.6-7.8c.4-.3-.1-.5-.6-.2L7.1 13l.6 2Z"/></svg>'
TT='<svg viewBox="0 0 24 24"><path fill="currentColor" d="M16.6 3c.4 2.3 1.8 3.8 4.1 4v3.1c-1.5.1-2.9-.4-4.1-1.2v6.3c0 3.5-2.6 5.8-5.9 5.8-3.4 0-5.8-2.5-5.8-5.6 0-3.4 2.9-5.9 6.5-5.5v3.3c-1.7-.4-3.3.6-3.3 2.2 0 1.4 1.1 2.4 2.5 2.4 1.6 0 2.6-1 2.6-3V3h3.4Z"/></svg>'
NOISE="url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")"
import base64
LOGO='data:image/svg+xml;base64,'+base64.b64encode(open(os.path.join(R,'assets','logo_black.svg'),'rb').read()).decode()
def page(b):  # b = bleed in mm (0 for the site, 2 for print)
    W,H=85.6+2*b,54+2*b;o=4.2+b
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:{W}mm {H}mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#0A0A0C}}
body{{font-family:Manrope,sans-serif;-webkit-font-smoothing:antialiased;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.card{{position:relative;width:{W}mm;height:{H}mm;overflow:hidden;color:#F3F3F5;page-break-after:always;break-after:page;
 background:radial-gradient(90% 120% at 85% -10%,rgba(200,32,47,.75),transparent 60%),radial-gradient(60% 80% at -10% 110%,rgba(200,32,47,.35),transparent 60%),#0A0A0C}}
.card:last-child{{page-break-after:auto;break-after:auto}}
.ov{{position:absolute;inset:0;background:linear-gradient(115deg,transparent 35%,rgba(255,255,255,.05) 48%,transparent 60%)}}
.gr{{position:absolute;inset:0;background-image:{NOISE};opacity:.14;mix-blend-mode:overlay}}
.wm{{position:absolute;left:{o}mm;top:{o}mm;filter:invert(1)}}
.f .wm{{width:31mm}}.b .wm{{width:23mm}}
.lab,.cap,.info,.rule,.q small{{color:rgba(243,243,245,.66)}}
.f .lab{{position:absolute;right:{o}mm;top:{o+.7}mm;font-weight:600;font-size:1.95mm}}
.f .pct{{position:absolute;left:{o-.6}mm;bottom:{o-1.3}mm;font-weight:800;font-size:12.4mm;line-height:1;letter-spacing:-.05em}}
.f .cap{{position:absolute;right:{o}mm;bottom:{o+.1}mm;text-align:right;font-weight:500;font-size:1.95mm;line-height:1.4}}
.b .info{{position:absolute;left:{o}mm;top:{10.4+o}mm;width:29mm;font-size:2.1mm;line-height:1.42;font-weight:500}}
.b .info b{{display:block;margin-bottom:1mm;font-weight:800;font-size:2.7mm;color:#F3F3F5}}
.b .rule{{position:absolute;left:{o}mm;bottom:{o+.1}mm;width:28mm;font-size:1.9mm;line-height:1.4;font-weight:500}}
.qrs{{position:absolute;right:{o}mm;bottom:{o-.8}mm;display:flex;gap:2.8mm}}
.q{{width:19mm;text-align:center}}
.q .t{{width:19mm;height:19mm;padding:1.3mm;border-radius:1.4mm;background:#fff}}
.q .t svg{{display:block;width:100%;height:100%}}
.q .l{{display:flex;justify-content:center;align-items:center;gap:.8mm;margin-top:1.2mm;font-weight:700;font-size:2mm}}
.q .l svg{{width:2.3mm;height:2.3mm}}
.q small{{display:block;margin-top:.25mm;font-size:1.7mm}}
</style></head><body>
<div class="card f" id="front"><div class="ov"></div><div class="gr"></div><img class="wm" src="{LOGO}" alt="">
 <div class="lab">Картка клієнта</div><div class="pct">−5%</div><div class="cap">на кожне наступне<br>замовлення</div></div>
<div class="card b" id="back"><div class="ov"></div><div class="gr"></div><img class="wm" src="{LOGO}" alt="">
 <div class="info"><b>Твоя знижка −5%</b>Замовляй з того ж ніку в Telegram — знижку менеджер врахує сам.</div>
 <div class="rule">Скануй QR, щоб першим бачити нові дропи</div>
 <div class="qrs"><div class="q"><div class="t">{tg}</div><div class="l">{TG}Telegram</div><small>@themasonclub</small></div>
 <div class="q"><div class="t">{tt}</div><div class="l">{TT}TikTok</div><small>@masonclub1</small></div></div></div>
</body></html>'''
def shot(br,b,scale):
    pg=br.new_page(viewport={'width':400,'height':500},device_scale_factor=scale)
    pg.set_content(page(b));pg.wait_for_timeout(400);pg.evaluate('document.fonts.ready')
    pg.evaluate("document.querySelectorAll('.card').forEach(c=>c.style.marginBottom='12mm')")  # keep the next card out of the shot
    out=[Image.open(io.BytesIO(pg.locator(s).screenshot())).convert('RGB') for s in ('#front','#back')]
    return pg,out
with sync_playwright() as p:
    br=p.chromium.launch()
    pg,(f,bk)=shot(br,0,1040/(85.6/25.4*96))                       # site
    for im,n in ((f,'card.webp'),(bk,'card_b.webp')):im.resize((1040,656),Image.LANCZOS).save(os.path.join(R,'assets',n),quality=90)
    pg.close()
    pg,(f,bk)=shot(br,2,600/96)                                     # print, 600 dpi
    f.save(os.path.join(R,'print','mason-club-karta-lytse-600dpi.png'));bk.save(os.path.join(R,'print','mason-club-karta-zvorot-600dpi.png'))
    pg.evaluate("document.querySelectorAll('.card').forEach(c=>c.style.marginBottom='')")
    pg.pdf(path=os.path.join(R,'print','mason-club-karta-druk.pdf'),width='89.6mm',height='58mm',print_background=True)
    br.close()
print('ok')
