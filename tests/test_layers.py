"""Вікна й меню не налазять одне на одне: для кожного стану (і для кількох, відкритих одне з одного)
перевіряє, що кнопки «закрити» і головні кнопки зверху, ніщо їх не перекриває, і що зайві вікна закрились."""
import asyncio, json
from playwright.async_api import async_playwright
from web import serve, browser, check, done, cors, WORKER

TOP = r"""(sels=>sels.map(sel=>{const e=document.querySelector(sel);if(!e)return [sel,'немає'];
 const r=e.getBoundingClientRect();if(!r.width||!r.height||getComputedStyle(e).visibility==='hidden')return [sel,'не видно'];
 if(r.bottom<0||r.top>innerHeight||r.right<0||r.left>innerWidth)return [sel,'за екраном'];
 const cx=r.left+r.width/2,cy=r.top+r.height/2,pts=[[cx,cy],[r.left+r.width*.3,cy],[r.right-r.width*.3,cy]];
 for(const [x,y] of pts){const t=document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,x)),Math.min(innerHeight-1,Math.max(0,y)));
  if(!t||!(t===e||e.contains(t))){const n=t?(t.id?'#'+t.id:t.tagName.toLowerCase()+'.'+[...t.classList].join('.')):'—';return [sel,'перекрито: '+n]}}
 return [sel,'ok']}))"""
OPEN = r"""(()=>{const on=s=>{const e=document.querySelector(s);return !!e&&(e.classList.contains('on')||e.classList.contains('open'))};
 return {pv:document.documentElement.classList.contains('pv-open'),drawer:on('#drawer'),sr:on('.srch'),mnav:on('#mnav'),fside:on('#fside'),
  modal:[...document.querySelectorAll('.modal.on')].map(m=>m.id),ov:on('.ov')}})()"""


async def fake(route):
    r = route.request
    if r.method == 'OPTIONS':
        return await route.fulfill(**cors({}, 204))
    if 'novaposhta' in r.url:
        body = json.loads(r.post_data or '{}'); m = body.get('calledMethod', '')
        data = [{"Ref": "c1", "Description": "Умань", "AreaDescription": "Черкаська", "SettlementTypeDescription": "місто", "Present": "м. Умань, Черкаська обл.", "MainDescription": "Умань", "Area": "Черкаська", "DeliveryCity": "c1", "Warehouses": 5}] if 'Settlement' in m or 'Cities' in m else \
               [{"Ref": "w1", "Description": "Відділення №1: вул. Європейська, 1", "Number": "1", "ShortAddress": "вул. Європейська, 1"}]
        payload = {"success": True, "data": [{"TotalCount": 1, "Addresses": data}] if m == 'searchSettlements' else data}
        return await route.fulfill(**cors(payload))
    await route.fulfill(**cors({'ok': True, 'orders': []}))


async def run(b, url, w, mob):
    ctx = await b.new_context(viewport={'width': w, 'height': 844 if mob else 900}, is_mobile=mob, has_touch=mob)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.add_init_script("sessionStorage.setItem('mason_i4','1');navigator.share=undefined;")
    await pg.route(WORKER, fake); await pg.route('https://api.novaposhta.ua/**', fake)
    await pg.route('https://api.github.com/**', lambda r: r.fulfill(status=404, body='{}'))
    await pg.goto(url); await pg.wait_for_timeout(2200)
    pid = await pg.evaluate("document.querySelector('[data-id]').dataset.id")

    async def top(name, sels):
        await pg.wait_for_timeout(550)
        res = await pg.evaluate(TOP, sels)
        bad = [f'{s} — {m}' for s, m in res if m != 'ok']
        check(not bad, f'{name}: кнопки зверху і не перекриті' + ('' if not bad else ' → ' + '; '.join(bad)))

    async def only(name, **want):
        o = await pg.evaluate(OPEN)
        extra = [k for k, v in o.items() if k != 'ov' and v and not want.get(k)]
        check(not extra, f'{name}: інші вікна закриті' + ('' if not extra else f' → ще відкрито {extra}'))

    async def reset():
        for _ in range(3):
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(120)
        await pg.evaluate("document.querySelector('.hd .hb').click()"); await pg.wait_for_timeout(400)

    # товар
    await pg.evaluate(f"openProduct('{pid}')")
    await top('сторінка товару', ['#pvBack', '#pvFav', '#pvCart', '#pvAdd'])
    await only('сторінка товару', pv=1)
    # товар → тост (сердечко) не перекриває верхні кнопки
    await pg.click('#pvFav'); await pg.wait_for_timeout(200)
    await top('товар + підказка «Додано в обране»', ['#pvBack', '#pvCart', '#pvAdd'])
    # товар → розмірна сітка
    await pg.locator('#pvbox .lnk, #pvbox .chip.sg').first.click()
    await top('товар → розмірна сітка', ['#sizeM .dh .ib'])
    await only('товар → розмірна сітка', pv=1, modal=['sizeM'])
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
    o = await pg.evaluate(OPEN); check(o['pv'] and not o['modal'], 'Escape закриває спершу верхнє вікно (сітку), товар лишається')
    # товар → у кошик → кошик поверх товару
    await pg.locator('#pvSz button:not([disabled]):not(.x)').first.click(); await pg.click('#pvAdd'); await pg.wait_for_timeout(450)
    hit = await pg.evaluate("""(()=>{const t=document.querySelector('.toast.on');if(!t)return 'немає';const a=t.getBoundingClientRect();
      return ['#dclose','#checkout','#dT','#pvBack','#pvCart'].filter(s=>{const e=document.querySelector(s);if(!e||!e.offsetParent)return false;const b=e.getBoundingClientRect();
      return b.width&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom}).join(', ')})()""")
    check(hit in ('', 'немає'), 'підказка «Додано» не налазить на заголовок і кнопки' + ('' if hit in ('', 'немає') else ' → ' + hit))
    await pg.wait_for_timeout(450)
    if not (await pg.evaluate(OPEN))['drawer']:
        await pg.click('#pvCart'); await pg.wait_for_timeout(600)
    await top('товар → кошик (з підказкою «Додано»)', ['#dclose', '#checkout', '#dl .qty button'])
    # кошик → оформлення → підказки міста
    await pg.click('#checkout')
    await top('оформлення', ['#coBack', '#dclose', '#coGo'])
    city = pg.locator('#coCity, #dvCo input[name=city], #dvCo [autocomplete*=address-level2]').first
    if await city.count():
        await city.click(); await city.type('Ума', delay=40); await pg.wait_for_timeout(1200)
        lst = await pg.evaluate("(()=>{const l=[...document.querySelectorAll('#dvCo .acl')].find(x=>!x.hidden&&x.offsetParent);if(!l)return 'немає';const li=l.querySelector('li');return li?'li':'порожньо'})()")
        if lst == 'li':
            await top('оформлення: список міст', ['#dvCo .acl:not([hidden]) li'])
    await reset()
    o = await pg.evaluate(OPEN); check(not any([o['pv'], o['drawer'], o['sr'], o['mnav'], o['modal']]), 'Escape закриває все по черзі')

    # пошук → результат → товар (пошук має закритись)
    await (pg.click('.tabbar [data-tb=search]') if mob else pg.click('#srBtn'))
    await top('пошук', ['#srIn', '.srbox .ib'])
    await pg.fill('#srIn', 'jac'); await pg.wait_for_timeout(500)
    await pg.locator('#srRes .sri').first.click()
    await top('пошук → товар', ['#pvBack', '#pvAdd'])
    await only('пошук → товар', pv=1)
    await reset()

    if mob:
        await pg.click('#burger')
        await top('мобільне меню', ['#mclose', '#mnav a[href="#drop"]', '#mnav a[href="#contact"]'])
        await only('мобільне меню', mnav=1)
        tb = await pg.evaluate("(()=>{const r=document.querySelector('.tabbar').getBoundingClientRect();return r.top<innerHeight-2})()")
        check(not tb, 'мобільне меню: нижня панель схована')
        await reset()
        await pg.evaluate("goCatalog()"); await pg.wait_for_timeout(500)
        await pg.click('#fOpen')
        await top('фільтри', ['#fDone', '#fside .fsx', '#fside .fsh'])
        await only('фільтри', fside=1)
        await pg.click('#fDone'); await pg.wait_for_timeout(500)
        o = await pg.evaluate(OPEN); check(not o['fside'], '«Показати» закриває фільтри')
        await reset()
    else:
        await pg.locator('.hd .ndw').first.hover()
        await top('випадне меню категорій', ['#navDD a'])
        await pg.mouse.move(640, 700); await reset()

    # кабінет
    await pg.click('#accBtn')
    await top('кабінет', ['#accBtn', '#accp .acgo, #accp .btn'])
    await reset()

    # адмінка
    await pg.evaluate("document.getElementById('ghKey').value='ghp_'+'x'.repeat(36);document.getElementById('ghGo').click()"); await pg.wait_for_timeout(900)
    await pg.evaluate("document.getElementById('admM').classList.add('on')")
    await top('адмінка', ['#admM .dh .ib:last-child', '#admM .atabs .chip'])
    await reset()

    check(not errs, 'без помилок JS' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    await ctx.close()


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, m in ((390, True), (1280, False)):
            print(f'\n— вікна й меню, {w}px'); await run(b, url, w, m)
        await b.close()
    srv.shutdown(); done()

asyncio.run(main())
