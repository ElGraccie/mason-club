"""Оформлення замовлення: без галочки згоди замовлення не надсилається, з галочкою — йде на worker."""
import asyncio, json
from playwright.async_api import async_playwright
from web import serve, browser, page, check, done, cors, WORKER, ROOT
import os

SHOP = json.load(open(os.path.join(ROOT, 'data', 'shop.json'), encoding='utf-8'))['products']
PID, PR = next((k, v) for k, v in SHOP.items() if any(z not in v.get('so', []) for z in v['s']))
CART = [{'id': PID, 's': next(z for z in PR['s'] if z not in PR.get('so', [])), 'q': 1}]

async def main():
    srv, url = serve()
    sent = []

    async def worker(route):
        if route.request.method == 'POST':
            sent.append(json.loads(route.request.post_data or '{}'))
            await route.fulfill(**cors({'ok': True}))
        else:
            await route.fulfill(**cors({}))

    async with async_playwright() as p:
        b = await browser(p)
        for w, mob in ((390, True), (1280, False)):
            print(f'\n— оформлення, {w}px')
            sent.clear()
            pg = await page(b, url, w, 844 if mob else 900, mob, init=f"localStorage.setItem('mason_cart2',{json.dumps(json.dumps(CART))})")
            await pg.route(WORKER, worker)
            await pg.route('https://challenges.cloudflare.com/**', lambda r: r.abort())
            await pg.evaluate("document.getElementById('cartBtn').click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("document.getElementById('checkout').click()")
            await pg.wait_for_timeout(700)
            box = await pg.locator('#coOk').bounding_box()
            check(box is not None and box['width'] >= 16, 'галочку згоди видно у формі')
            await pg.fill('#coN', 'Іван Петренко')
            await pg.fill('#coP', '+380671234567')
            await pg.fill('#coT', '@ivan_test')
            await pg.fill('#coC', 'Умань')
            await pg.fill('#coB', 'Відділення №1')
            await pg.evaluate("document.querySelectorAll('.acl').forEach(e=>e.hidden=true)")
            await pg.click('#coGo')
            await pg.wait_for_timeout(600)
            msg = await pg.text_content('#coMsg')
            check('галочку' in (msg or ''), f'без галочки — підказка поставити її («{(msg or "").strip()[:60]}»)')
            check(not sent, 'без галочки замовлення не надіслано')
            check(await pg.evaluate("document.getElementById('coOk').closest('label').classList.contains('bad')"), 'рядок згоди підсвічено')
            await pg.check('#coOk')
            check(not await pg.evaluate("document.getElementById('coOk').closest('label').classList.contains('bad')"), 'після галочки підсвітка зникла')
            await pg.click('#coGo')
            await pg.wait_for_timeout(6000)
            check(len(sent) == 1, 'з галочкою замовлення надіслано на worker')
            check(not await pg.is_hidden('#coDone'), 'показано «Замовлення надіслано»')
            check(not pg.errs, 'без помилок JS' + (f': {pg.errs[:2]}' if pg.errs else ''))
            await pg.context.close()
        await b.close()
    srv.shutdown()
    done()


asyncio.run(main())
