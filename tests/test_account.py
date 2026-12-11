"""Адмінка → «Кабінет покупця» → перегляд, приховування картки, вихід. Worker підроблений, нічого не надсилається."""
import asyncio, json
from playwright.async_api import async_playwright
from web import serve, browser, check, done, cors, WORKER

ORDERS = [{"id": "MC-7K2QF", "ts": 1764800000000, "st": "sent", "ttn": "20451234567890", "total": 8900, "city": "Київ", "branch": "Відділення №12",
           "items": [{"n": "Jacket", "s": "M", "q": 1, "p": 8900}], "track": {"status": "Прибув у відділення", "date": "05.12.2026 14:00:00"}}]
JOURNAL = [{"id": "MC-7K2QF", "t": 1764800000000, "n": "Іван", "tg": "@buyer_one", "c": "Київ", "sum": 8900, "q": 1, "st": "sent", "ttn": "2045", "k": "o:1:MC-7K2QF"}]
OWN = 'c' * 64


async def run(b, url, w, mobile):
    st = {'noCard': False}

    async def fake_worker(route):
        r = route.request
        if r.method == 'OPTIONS':
            return await route.fulfill(**cors({}, 204))
        if r.method == 'GET':
            return await route.fulfill(**cors({'ok': True, 'orders': JOURNAL}))
        body = json.loads(r.post_data or '{}')
        if 'asacc' in body:
            a = body['asacc']
            if not r.headers.get('x-gh-token', '').startswith('ghp_'):
                return await route.fulfill(**cors({'ok': False, 'error': 'auth'}, 401))
            if a['do'] == 'view':
                return await route.fulfill(**cors({'ok': True, 'token': 'v' * 64, 'nick': a['nick'].lower(), 'exp': 1e13}))
            st['noCard'] = a['hide']
            return await route.fulfill(**cors({'ok': True, 'noCard': a['hide']}))
        a = body.get('acc', {})
        if a.get('do') == 'orders':
            own = a['token'] == OWN
            return await route.fulfill(**cors({'ok': True, 'nick': 'admin_self' if own else 'buyer_one', 'orders': [] if own else ORDERS,
                                               'watches': [] if own else [{'id': 'zz', 's': 'M', 'n': 'Худі'}],
                                               'card': not own and not st['noCard'], 'noCard': not own and st['noCard'], 'view': not own}))
        await route.fulfill(**cors({'ok': True}))

    ctx = await b.new_context(viewport={'width': w, 'height': 900}, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(WORKER, fake_worker)
    await pg.route('https://api.github.com/**', lambda r: r.fulfill(status=201, content_type='application/json', body='{"sha":"x"}') if 'git/blobs' in r.request.url else r.fulfill(status=404, body='{}'))
    await pg.add_init_script("sessionStorage.setItem('mason_i4','1');if(!localStorage.getItem('mason_acc'))localStorage.setItem('mason_acc',JSON.stringify({t:'" + OWN + "',nick:'admin_self'}))")
    await pg.goto(url); await pg.wait_for_timeout(2500)
    await pg.evaluate("document.getElementById('ghKey').value='ghp_'+'x'.repeat(36);document.getElementById('ghGo').click()"); await pg.wait_for_timeout(1200)
    await pg.evaluate("document.getElementById('admM').classList.add('on');document.querySelector('[data-at=orders]').click();document.getElementById('oLoad').click()"); await pg.wait_for_timeout(800)
    check(await pg.locator('.ovw').count() > 0, 'у журналі нік покупця — це посилання на його кабінет')
    await pg.fill('#avN', '@Buyer_One'); await pg.click('#avGo'); await pg.wait_for_timeout(1500)
    s = await pg.evaluate("""({adm:document.getElementById('admM').classList.contains('on'),view:!!document.querySelector('.acview'),out:!!document.getElementById('accOut'),
        form:!!document.getElementById('accF'),unw:document.querySelectorAll('[data-unw]').length,kt:(document.getElementById('accKT')||{}).textContent,
        own:JSON.parse(localStorage.getItem('mason_acc')).nick})""")
    check(not s['adm'] and s['view'], 'відкрився кабінет у режимі перегляду з рамкою зверху')
    check(not s['out'] and not s['form'] and s['unw'] == 0, 'у перегляді немає «Вийти», даних адміна і кнопок «Прибрати»')
    check(s['own'] == 'admin_self', 'власний вхід адміна в кабінет не затерся')
    await pg.click('#accKT'); await pg.wait_for_timeout(1200)
    k = await pg.evaluate("({kt:document.getElementById('accKT').textContent,fig:getComputedStyle(document.querySelector('.ackfig')).display})")
    check(k['kt'] == 'Показати картку' and k['fig'] == 'none', '«Сховати картку» ховає картку цьому покупцю')
    await pg.reload(); await pg.wait_for_timeout(2300)
    await pg.evaluate("document.getElementById('accBtn').click()"); await pg.wait_for_timeout(1500)
    check(await pg.locator('.acview').count() == 1, 'після оновлення сторінки перегляд триває (до закриття вкладки)')
    await pg.click('#accVX'); await pg.wait_for_timeout(1000)
    e = await pg.evaluate("({adm:document.getElementById('admM').classList.contains('on'),ss:sessionStorage.getItem('mason_accv')})")
    check(e['adm'] and e['ss'] is None, '«Вийти з перегляду» повертає в адмінку')
    await pg.evaluate("document.getElementById('admM').classList.remove('on');document.getElementById('accBtn').click()"); await pg.wait_for_timeout(1500)
    o = await pg.evaluate("({view:!!document.querySelector('.acview'),out:!!document.getElementById('accOut')})")
    check(not o['view'] and o['out'], 'після виходу знову власний кабінет адміна')
    await pg.evaluate("setNoCard(true)")
    check(await pg.evaluate("getComputedStyle(document.querySelector('.ackfig')).display") == 'none', 'загальний вимикач ховає картку на всьому сайті')
    await pg.evaluate("setNoCard(false)")
    check(not errs, 'без помилок JS' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    await ctx.close()


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, m in ((1280, False), (390, True)):
            print(f'\n— кабінет з адмінки, {w}px'); await run(b, url, w, m)
        await b.close()
    srv.shutdown(); done()

asyncio.run(main())
