"""Скриншоти всіх екранів і панелей сайту — для ручної перевірки дизайну.
Запуск: python3 tests/screens.py <мітка>   → tests/shots/<мітка>/*.png (папка не комітиться).
Worker і GitHub підроблені, нічого нікуди не надсилається."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
from web import serve, browser, cors, WORKER, ROOT

TAG = sys.argv[1] if len(sys.argv) > 1 else 'now'
OUT = os.path.join(ROOT, 'tests', 'shots', TAG)
os.makedirs(OUT, exist_ok=True)
ORDERS = [{"id": "MC-7K2QF", "ts": 1764800000000, "st": "sent", "ttn": "20451234567890", "total": 8899, "city": "Київ", "branch": "Відділення №12",
           "items": [{"n": "Jacket 2003", "s": "M", "q": 1, "p": 8899}], "track": {"status": "Прибув у відділення", "date": "05.12.2026 14:00:00"}}]


async def fake_worker(route):
    r = route.request
    if r.method == 'OPTIONS':
        return await route.fulfill(**cors({}, 204))
    if r.method == 'GET':
        return await route.fulfill(**cors({'ok': True, 'orders': [{"id": "MC-7K2QF", "t": 1764800000000, "n": "Іван", "tg": "@buyer_one", "c": "Київ", "sum": 8899, "q": 1, "st": "sent", "ttn": "2045", "k": "o:1"}]}))
    b = json.loads(r.post_data or '{}')
    if b.get('acc', {}).get('do') == 'orders':
        return await route.fulfill(**cors({'ok': True, 'nick': 'buyer_one', 'orders': ORDERS, 'watches': [{'id': 'zz', 's': 'M', 'n': 'Худі'}], 'card': True}))
    await route.fulfill(**cors({'ok': True}))


async def new(b, url, w, mob, acc=False):
    ctx = await b.new_context(viewport={'width': w, 'height': 844 if mob else 900}, is_mobile=mob, has_touch=mob)
    pg = await ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    init = "sessionStorage.setItem('mason_i4','1');"
    if acc:
        init += "localStorage.setItem('mason_acc',JSON.stringify({t:'c'.repeat(64),nick:'buyer_one'}));"
    await pg.add_init_script(init)
    await pg.route(WORKER, fake_worker)
    await pg.route('https://api.github.com/**', lambda r: r.fulfill(status=201, content_type='application/json', body='{"sha":"x"}') if 'git/blobs' in r.request.url else r.fulfill(status=404, body='{}'))
    await pg.goto(url)
    await pg.wait_for_timeout(2000)
    return pg


async def shot(pg, name, full=False):
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, name + '.png'), full_page=full)
    print('  ·', name)


async def safe(pg, js):
    try:
        await pg.evaluate(js)
    except Exception as e:
        print('    (пропущено:', str(e).split('\n')[0][:80], ')')


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, mob, s in ((1280, False, 'd'), (390, True, 'm')):
            print(f'— {w}px')
            pg = await new(b, url, w, mob)
            pid = await pg.evaluate("(document.querySelector('[data-id]')||{dataset:{}}).dataset.id||''")
            await shot(pg, f'{s}_01_home_top')
            H = await pg.evaluate('document.documentElement.scrollHeight')
            for y in range(0, H, 500):
                await pg.evaluate(f'scrollTo(0,{y})'); await pg.wait_for_timeout(80)
            await pg.wait_for_timeout(1000); await pg.evaluate('scrollTo(0,0)')
            await shot(pg, f'{s}_02_home_full', True)
            if not mob:
                await pg.locator('.hd .ndw').first.hover(); await shot(pg, f'{s}_03_nav_dropdown'); await pg.mouse.move(700, 800)
            else:
                await safe(pg, "document.getElementById('burger').click()"); await shot(pg, f'{s}_03_menu'); await safe(pg, "document.getElementById('mclose').click()")
            await safe(pg, "document.getElementById('srBtn').click()"); await pg.wait_for_timeout(400)
            if await pg.locator('#srIn').is_visible():
                await pg.fill('#srIn', 'j'); await shot(pg, f'{s}_04_search'); await pg.keyboard.press('Escape')
            await safe(pg, "goCatalog()"); await shot(pg, f'{s}_05_catalog')
            if mob and await pg.locator('#fOpen').count():
                await safe(pg, "document.getElementById('fOpen').click()"); await shot(pg, f'{s}_06_filters'); await pg.keyboard.press('Escape'); await safe(pg, "document.querySelector('#fside .x,#fClose')&&document.querySelector('#fside .x,#fClose').click()")
            await safe(pg, f"openProduct('{pid}')"); await shot(pg, f'{s}_07_product')
            sg = pg.locator('#pvbox .chip.sg, #pvbox [data-size]').first
            if await sg.count():
                await sg.click(); await shot(pg, f'{s}_08_size_chart'); await safe(pg, "document.getElementById('sgX')&&document.getElementById('sgX').click()")
            await safe(pg, "(document.querySelector('#pvSz button:not([disabled])')||{click(){}}).click()")
            await safe(pg, "document.getElementById('pvAdd').click()"); await pg.wait_for_timeout(700)
            if not await pg.evaluate("document.getElementById('drawer').classList.contains('on')"):
                await safe(pg, "closeProduct();document.getElementById('cartBtn').click()")
            await shot(pg, f'{s}_09_cart')
            await safe(pg, "document.getElementById('checkout').click()"); await shot(pg, f'{s}_10_checkout')
            await pg.context.close()
            # account
            pg = await new(b, url, w, mob)
            await safe(pg, "document.getElementById('accBtn').click()"); await shot(pg, f'{s}_11_account_login')
            await pg.context.close()
            pg = await new(b, url, w, mob, acc=True)
            await safe(pg, "document.getElementById('accBtn').click()"); await pg.wait_for_timeout(800); await shot(pg, f'{s}_12_account_orders', True)
            await pg.context.close()
            # admin
            pg = await new(b, url, w, mob)
            await safe(pg, "document.getElementById('ghKey').value='ghp_'+'x'.repeat(36);document.getElementById('ghGo').click()"); await pg.wait_for_timeout(1000)
            await safe(pg, "document.getElementById('admM').classList.add('on')")
            tabs = await pg.evaluate("[...document.querySelectorAll('[data-at]')].map(e=>e.dataset.at)")
            for t in tabs:
                await safe(pg, f"document.querySelector('[data-at={t}]').click()")
                if t == 'orders':
                    await safe(pg, "document.getElementById('oLoad')&&document.getElementById('oLoad').click()")
                await shot(pg, f'{s}_13_admin_{t}')
            if pg.errs:
                print('  помилки JS:', pg.errs[:3])
            await pg.context.close()
        await b.close()
    srv.shutdown()
    print('готово:', OUT)

asyncio.run(main())
