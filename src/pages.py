"""Збирає сайт для GitHub Pages у папку _site:
  - копіює сам сайт (index.html, assets, data, img);
  - робить окрему сторінку для кожного товару p/<id>/ — з назвою, фото, ціною й розмірами,
    щоб Google бачив товари, а посилання в Telegram/Instagram показували фото й ціну;
  - пише sitemap.xml і robots.txt.
Запускається автоматично (.github/workflows/pages.yml) після кожного збереження в адмінці.
Локально: python3 src/pages.py
"""
import html, json, os, re, shutil, sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_site')
SITE = os.environ.get('SITE_URL', 'https://elgraccie.github.io/mason-club/').rstrip('/') + '/'
EXT = {'w': 'webp', 'j': 'jpg', 'p': 'png', 'g': 'gif'}
SAFE_ID = re.compile(r'^[A-Za-z0-9_-]{1,40}$')

try:
    from PIL import Image
except Exception:  # без Pillow сторінки все одно будуть, просто превью буде з webp
    Image = None


def e(s):
    return html.escape(str(s or ''), quote=True)


def money(n):
    return f'{int(n):,}'.replace(',', ' ') + ' ₴'


def img_path(i):
    return f'img/{i}.{EXT.get(i[-1:], "webp")}'


def og_image(pid, img_id, out_dir):
    """Перше фото товару як JPG до 1200 px — його розуміють усі месенджери."""
    src = os.path.join(ROOT, img_path(img_id))
    if not os.path.exists(src):
        return ''
    if Image is None:
        return SITE + img_path(img_id)
    try:
        im = Image.open(src).convert('RGB')
        im.thumbnail((1200, 1200))
        im.save(os.path.join(out_dir, 'og.jpg'), 'JPEG', quality=84, optimize=True, progressive=True)
        return f'{SITE}p/{pid}/og.jpg'
    except Exception:
        return SITE + img_path(img_id)


PAGE = '''<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'none'; object-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="icon" type="image/png" sizes="32x32" href="../../assets/fav32.png">
<link rel="apple-touch-icon" href="../../assets/fav180.png">
<meta property="og:type" content="product">
<meta property="og:site_name" content="Mason Club">
<meta property="og:locale" content="uk_UA">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{og_img}
<meta property="product:price:amount" content="{price}">
<meta property="product:price:currency" content="UAH">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
<style>
*{{box-sizing:border-box}}html{{background:#0b0b0b;color:#f2f2f2;-webkit-text-size-adjust:100%}}
body{{margin:0;font:16px/1.55 Manrope,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}}
a{{color:inherit}}
.top{{display:flex;justify-content:space-between;align-items:center;padding:14px 20px;border-bottom:1px solid rgba(255,255,255,.1)}}
.top img{{height:34px;display:block}}.top a.c{{font-size:14px;opacity:.75;text-decoration:none}}
main{{max-width:1080px;margin:0 auto;padding:28px 20px 60px;display:grid;grid-template-columns:1.1fr 1fr;gap:40px;align-items:start}}
.ph{{display:grid;gap:10px}}
.ph img{{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:22px;background:#161616;display:block}}
.ph .more{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}.ph .more img{{border-radius:12px}}
.none{{aspect-ratio:4/5;border-radius:22px;background:linear-gradient(180deg,#222,#141414);display:grid;place-items:center;color:#777}}
.b{{font-size:12px;letter-spacing:.14em;text-transform:uppercase;opacity:.65;margin:0 0 6px}}
h1{{font-size:clamp(28px,4vw,44px);line-height:1.08;margin:0 0 12px;letter-spacing:-.01em}}
.pr{{font-size:24px;font-weight:800;margin:0 0 20px}}.pr s{{opacity:.45;font-weight:500;font-size:18px;margin-right:10px}}
.sz{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px;padding:0;list-style:none}}
.sz li{{min-width:48px;height:44px;padding:0 12px;display:grid;place-items:center;border:1px solid rgba(255,255,255,.22);border-radius:12px;font-weight:700}}
.sz li.x{{opacity:.35;text-decoration:line-through}}
.btn{{display:inline-flex;align-items:center;justify-content:center;width:100%;min-height:54px;border-radius:999px;background:#f2f2f2;color:#0b0b0b;font-weight:800;text-decoration:none;font-size:16px}}
.btn.o{{background:transparent;color:#f2f2f2;border:1px solid rgba(255,255,255,.3);margin-top:10px}}
.d{{margin:24px 0 0;opacity:.8;white-space:pre-line}}
ul.i{{margin:24px 0 0;padding:0;list-style:none;border-top:1px solid rgba(255,255,255,.1)}}
ul.i li{{padding:12px 0;border-bottom:1px solid rgba(255,255,255,.1);font-size:14px;opacity:.75}}
.m{{margin:0 0 22px;padding:14px 16px;border:1px solid rgba(255,255,255,.14);border-radius:16px}}.m h2{{margin:0 0 8px;font-size:14px}}.m dl{{margin:0;display:flex;flex-wrap:wrap;gap:18px}}.m dt{{font-size:12px;opacity:.6}}.m dd{{margin:0;font-size:20px;font-weight:800}}
.rp{{text-transform:none;letter-spacing:.02em}}
.sold{{display:inline-block;margin:0 0 16px;padding:4px 12px;border-radius:999px;background:#f2f2f2;color:#0b0b0b;font-weight:800;font-size:13px}}
@media(max-width:760px){{main{{grid-template-columns:1fr;gap:22px;padding-top:18px}}}}
</style>
</head>
<body>
<header class="top"><a href="../../" aria-label="Mason Club — головна"><img src="../../assets/logo.webp" alt="Mason Club"></a><a class="c" href="../../#drop">Весь каталог</a></header>
<main>
<div class="ph">{photos}</div>
<div>
{sold}{brand}<h1>{name}</h1>
<p class="pr">{price_html}</p>
{sizes}
{meas}
<a class="btn" href="../../#p-{pid}">{cta}</a>
<a class="btn o" href="https://t.me/masonclubb" target="_blank" rel="noopener">Написати менеджеру</a>
{descr}
<ul class="i"><li>Доставка Новою Поштою за 1–2 дні</li><li>Передплата 100 ₴, решта при отриманні</li><li>Примірка у відділенні перед оплатою</li></ul>
</div>
</main>
</body>
</html>
'''


def product_page(pid, p, updated):
    out_dir = os.path.join(OUT, 'p', pid)
    os.makedirs(out_dir, exist_ok=True)
    name = str(p.get('n') or 'Товар')[:80]
    brand = str(p.get('b') or '')[:40]
    price = max(0, int(float(p.get('p') or 0)))
    old = max(0, int(float(p.get('op') or 0)))
    sizes = [str(s)[:12] for s in (p.get('s') or []) if str(s).strip()][:12]
    sold = [str(s) for s in (p.get('so') or [])]
    imgs = [i for i in (p.get('imgs') or []) if isinstance(i, str) and SAFE_ID.match(i)][:8]
    imgs = [i for i in imgs if os.path.exists(os.path.join(ROOT, img_path(i)))]
    all_sold = bool(sold) and (all(s in sold for s in sizes) if sizes else '*' in sold)
    desc_txt = str(p.get('d') or '').strip()[:1200]
    mm = p.get('m') if isinstance(p.get('m'), dict) else {}
    ML = [(k, l) for k, l in (('l', 'Довжина'), ('w', 'Ширина по грудях'), ('sl', 'Рукав'), ('ws', 'Талія')) if str(mm.get(k, '')).isdigit() and 0 < int(mm[k]) < 400]
    url = f'{SITE}p/{pid}/'

    free = [s for s in sizes if s not in sold]
    parts = ['Люкс-репліка.', f'{brand} {name}'.strip() + f' — {money(price)}.']
    if all_sold:
        parts.append('Продано.')
    elif free:
        parts.append('Розміри: ' + ', '.join(free) + '.')
    parts.append('Доставка Новою Поштою, передплата 100 ₴.')
    desc = ' '.join(parts)

    og = og_image(pid, imgs[0], out_dir) if imgs else SITE + 'assets/logo.png'
    og_img = (f'<meta property="og:image" content="{e(og)}">\n'
              f'<meta property="og:image:alt" content="{e(name)}">')

    ld = {
        '@context': 'https://schema.org', '@type': 'Product', 'name': name, 'url': url,
        'description': desc_txt or desc, 'category': str(p.get('c') or ''),
        'image': [SITE + img_path(i) for i in imgs] or [SITE + 'assets/logo.png'],
        'offers': {'@type': 'Offer', 'price': price, 'priceCurrency': 'UAH', 'url': url,
                   'availability': 'https://schema.org/' + ('OutOfStock' if all_sold else 'InStock'),
                   'itemCondition': 'https://schema.org/NewCondition'},
    }
    ld['brand'] = {'@type': 'Brand', 'name': 'Mason Club'}

    if imgs:
        photos = f'<img src="../../{img_path(imgs[0])}" alt="{e(name)}">'
        if len(imgs) > 1:
            photos += '<div class="more">' + ''.join(
                f'<img src="../../{img_path(i)}" alt="{e(name)}, фото {k + 2}" loading="lazy">' for k, i in enumerate(imgs[1:5])) + '</div>'
    else:
        photos = f'<div class="none">{e(name)}</div>'

    sizes_html = ('<ul class="sz" aria-label="Розміри">' + ''.join(
        f'<li class="x" title="Продано">{e(s)}</li>' if s in sold else f'<li>{e(s)}</li>' for s in sizes) + '</ul>') if sizes else ''

    page = PAGE.format(
        title=e(f'{name}{" — " + brand if brand else ""} (люкс-репліка) — Mason Club'),
        og_title=e(f'{name} — {money(price)}'),
        desc=e(desc), url=e(url), og_img=og_img, price=price,
        ld=json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'),
        photos=photos, sold='<span class="sold">Продано</span>' if all_sold else '',
        brand=f'<p class="b">{e(brand) + " · " if brand else ""}<span class="rp">Люкс-репліка</span></p>', name=e(name),
        price_html=(f'<s>{money(old)}</s>' if old > price else '') + money(price),
        sizes=sizes_html, pid=e(pid),
        meas=('<div class="m"><h2>Заміри, см</h2><dl>' + ''.join(f'<div><dt>{l}</dt><dd>{int(mm[k])}</dd></div>' for k, l in ML) + '</dl></div>') if ML else '',
        cta='Подивитись у каталозі' if all_sold else 'Обрати розмір і замовити',
        descr=f'<p class="d">{e(desc_txt)}</p>' if desc_txt else '',
    )
    with open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    return url


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    for name in ('index.html', '.nojekyll', 'favicon.ico'):
        if os.path.exists(os.path.join(ROOT, name)):
            shutil.copy(os.path.join(ROOT, name), OUT)
    for d in ('assets', 'data', 'img'):
        if os.path.isdir(os.path.join(ROOT, d)):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(OUT, d))

    shop = {}
    try:
        with open(os.path.join(ROOT, 'data', 'shop.json'), encoding='utf-8') as f:
            shop = json.load(f)
    except Exception as ex:
        print('shop.json не прочитано:', ex)
    products = shop.get('products') if isinstance(shop.get('products'), dict) else {}
    updated = datetime.fromtimestamp((shop.get('updated') or 0) / 1000 or datetime.now().timestamp(), timezone.utc).strftime('%Y-%m-%d')

    urls = [(SITE, updated)]
    for pid, p in products.items():
        if not SAFE_ID.match(pid) or not isinstance(p, dict):
            continue
        urls.append((product_page(pid, p, updated), updated))

    with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, d in urls:
            f.write(f'  <url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>\n')
        f.write('</urlset>\n')
    with open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(f'User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n')
    print(f'Готово: {len(urls) - 1} сторінок товарів, sitemap.xml, robots.txt')


if __name__ == '__main__':
    sys.exit(main())
