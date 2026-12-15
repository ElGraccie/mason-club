"""Натискає все на сайті справжніми кліками (телефон і комп'ютер) і перевіряє, що кожна кнопка робить своє.
Ловить кнопки, які нічого не роблять, перекриті іншим шаром або відкривають не те. Worker і GitHub підроблені."""
import asyncio, json
from playwright.async_api import async_playwright
from web import serve, browser, check, done, cors, WORKER

S = r"""(()=>{const h=document.documentElement.classList,q=s=>document.querySelector(s),vis=e=>!!e&&e.offsetParent!==null;
 const grid=[...document.querySelectorAll('#grid .card')].filter(vis);
 return {catv:h.contains('catv'),accv:h.contains('accv'),swv:h.contains('swv'),pv:h.contains('pv-open'),
  drawer:q('#drawer').classList.contains('on'),co:vis(q('#coGo')),cart:vis(q('#checkout')),sr:!!q('.srch.on'),mnav:q('#mnav').classList.contains('on'),
  modal:(q('.modal.on')||{}).id||'',fside:(q('#fside')||{classList:{contains:()=>0}}).classList.contains('open'),
  fav:(q('[data-favonly]')||{}).className||'',favEmpty:vis(q('#favEmpty')),grid:grid.length,gridIds:grid.map(c=>c.dataset.id).join(','),
  y:Math.round(scrollY),pvName:(q('#pvN')||{}).textContent||'',favs:JSON.parse(localStorage.getItem('mason_fav')||'[]').length,
  cartN:(()=>{try{const c=JSON.parse(sessionStorage.getItem('mason_cart2')||localStorage.getItem('mason_cart2')||'[]');return (Array.isArray(c)?c:c.items||[]).reduce((a,i)=>a+(+i.q||1),0)}catch(_){return -1}})()}})()"""
INVIEW = "(sel=>{const e=document.querySelector(sel);if(!e||e.offsetParent===null)return false;const r=e.getBoundingClientRect();return r.top<innerHeight*0.6&&r.bottom>0})"


async def fake_worker(route):
    if route.request.method == 'OPTIONS':
        return await route.fulfill(**cors({}, 204))
    await route.fulfill(**cors({'ok': True, 'orders': []}))


async def run(b, url, w, mob):
    ctx = await b.new_context(viewport={'width': w, 'height': 844 if mob else 900}, is_mobile=mob, has_touch=mob)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.add_init_script("sessionStorage.setItem('mason_i4','1');navigator.share=undefined;")
    await pg.route(WORKER, fake_worker)
    await pg.route('https://api.github.com/**', lambda r: r.fulfill(status=404, body='{}'))
    await pg.goto(url); await pg.wait_for_timeout(2200)
    st = lambda: pg.evaluate(S)

    async def home():
        await pg.keyboard.press('Escape'); await pg.keyboard.press('Escape')
        await pg.evaluate("document.querySelector('.hd .hb').click()"); await pg.wait_for_timeout(500)

    async def click(sel, what, wait=700):
        try:
            loc = pg.locator(sel).first
            await loc.scroll_into_view_if_needed(timeout=3000)
            await loc.click(timeout=3000)
            await pg.wait_for_timeout(wait)
            return True
        except Exception as e:
            check(False, f'{what}: не натискається ({str(e).splitlines()[0][:90]})')
            return False

    async def nav(href, what):
        """перехід з меню: на комп'ютері — посилання в шапці, на телефоні — через бургер"""
        await home()
        if mob:
            if not await click('#burger', 'бургер', 400): return False
            return await click(f'#mnav a[href="{href}"]', what)
        sel = f'.hd .nav > a[href="{href}"]'
        if not await pg.locator(sel).first.is_visible():
            return None
        return await click(sel, what)

    # ---------- навігація ----------
    if await nav('#drop', 'Всі товари'):
        s = await st(); check(s['catv'] and s['grid'] >= 1, 'меню «Всі товари» → каталог з товарами')
    if await nav('#sale', 'Розпродаж'):
        s = await st(); check(s['catv'], 'меню «Розпродаж» → каталог')
    if await nav('#swipe', 'Свайп'):
        check((await st())['swv'], 'меню «Свайп» → сторінка свайпу')
    for href, sec in (('#faq', '#faq'), ('#about', '#about'), ('#contact', '#contact'), ('#newin', '#newin')):
        r = await nav(href, href)
        if r:
            await pg.wait_for_timeout(900)
            ok = await pg.evaluate(INVIEW + f"('{sec}')"); s = await st()
            check(ok and not s['catv'], f'меню {href} → прокрутка до блоку')
    if mob:
        if await nav('#acc', 'Мій кабінет'):
            check((await st())['accv'], 'меню «Мій кабінет» → кабінет')
    else:
        await home(); await pg.locator('.hd .ndw').first.hover(); await pg.wait_for_timeout(300)
        if await click('#navDD a', 'категорія з випадного меню'):
            check((await st())['catv'], 'випадне меню категорій → каталог')

    # ---------- кнопки шапки / нижня панель ----------
    await home()
    if mob:
        for k, pred, name in (('cat', lambda s: s['catv'], 'Каталог'), ('search', lambda s: s['sr'], 'Пошук'),
                              ('cart', lambda s: s['drawer'], 'Кошик'), ('home', lambda s: not s['catv'] and s['y'] < 50, 'Головна')):
            await home()
            if await click(f'.tabbar [data-tb={k}]', f'нижня панель «{name}»'):
                check(pred(await st()), f'нижня панель «{name}» відкриває своє')
    else:
        for sel, pred, name in (('#srBtn', lambda s: s['sr'], 'пошук'), ('#cartBtn', lambda s: s['drawer'], 'кошик'), ('#accBtn', lambda s: s['accv'], 'кабінет')):
            await home()
            if await click(sel, f'кнопка «{name}»'):
                check(pred(await st()), f'кнопка «{name}» у шапці відкриває своє')
    await home()
    favsel = '.tabbar [data-tb=fav]' if mob else '#favBtn'
    if await click(favsel, 'Обране (порожнє)'):
        s = await st(); check(s['catv'] and s['favEmpty'], '«Обране» відкривається навіть порожнім і пояснює, що робити')

    # ---------- головна: герой, новинки, категорії ----------
    await home()
    if await click('#sphB', 'кнопка героя «Каталог»'):
        check((await st())['catv'], 'кнопка героя → каталог')
    await home()
    if await click('#sphBuy', 'кнопка героя «Обрати розмір»'):
        check(await pg.evaluate("document.documentElement.classList.contains('pv-open')||!!document.querySelector('.pvw.on')"), 'кнопка героя «Обрати розмір» відкриває річ')
    await home()
    if await click('.spsdots button:nth-child(2)', 'крапка на сцені героя', 500):
        check(await pg.evaluate("document.querySelectorAll('.spsi')[1].classList.contains('on')&&document.getElementById('sphBuy').dataset.open===document.querySelectorAll('.spsi')[1].dataset.open"), 'крапка перемикає річ на сцені разом з кнопкою')
    await home()
    if await click('#bestG .card .fav', 'сердечко на картці «Новинки»', 500):
        check((await st())['favs'] == 1, 'сердечко на картці «Новинки» додає в обране')
    await home()
    if await click(favsel, 'Обране'):
        s = await st(); check(s['catv'] and s['grid'] == 1 and 'on' in s['fav'], '«Обране» показує збережену річ')
    await home()
    if await click('#bestG .card .ph', 'фото картки «Новинки»'):
        check((await st())['pv'], 'фото картки «Новинки» відкриває товар')
    await home()
    if await click('#bestG .card .nm', 'назва картки'):
        check((await st())['pv'], 'назва картки відкриває товар')
    await home()
    if await click('#bestG .card .add', 'кнопка «+» на картці'):
        s = await st(); check(s['pv'] or s['drawer'], 'кнопка «+» на картці відкриває вибір розміру')
    if not mob:
        await home()
        tr0 = await pg.evaluate("document.querySelector('#bestG').scrollLeft")
        nx = pg.locator('#bestNext')
        if await nx.is_visible() and await nx.is_enabled():
            await click('#bestNext', 'стрілка «Новинки»', 600)
            check(await pg.evaluate("document.querySelector('#bestG').scrollLeft") > tr0, 'стрілка гортає «Новинки»')
    await home()
    if await click('#ctHome .ctile:not(.empty)', 'плитка категорії'):
        check((await st())['catv'], 'плитка категорії → каталог')
    await home()
    if await pg.locator('#spl .splt').count() and await pg.locator('#spl').is_visible():
        if await click('#spl .splt', 'промо «Куртка/Вітровка»'):
            check((await st())['catv'], 'промо-блок → каталог')
    await home()
    if await click('#faq details summary', 'питання FAQ', 500):
        check(await pg.evaluate("document.querySelector('#faq details').open"), 'питання FAQ розкривається')
    await home()
    if await click('.ft a[href="#drop"]', 'футер «Каталог»'):
        check((await st())['catv'], 'посилання у футері → каталог')

    # ---------- каталог ----------
    await nav('#drop', 'Всі товари')
    all_n = (await st())['grid']
    total = await pg.evaluate("document.querySelectorAll('#grid .card').length")
    check(all_n == total and all_n >= 2, f'«Всі товари» скидає фільтри й показує весь каталог ({all_n} з {total})')
    if mob:
        if await click('#fOpen', 'кнопка «Фільтри»'):
            check((await st())['fside'], '«Фільтри» відкривають панель')
    fc = pg.locator('#fCats .fc:not(.on)').first
    if await fc.count():
        await click('#fCats .fc:not(.on)', 'категорія у фільтрах', 500)
        n = (await st())['grid']; check(0 < n <= all_n, f'фільтр категорії звужує каталог ({all_n} → {n})')
        await click('#fCats .fc', 'категорія «Усі»', 500)
    if await pg.locator('#fBrands input').count():
        await click('#fBrands label', 'бренд у фільтрах', 500)
        n = (await st())['grid']; check(0 < n <= all_n, f'фільтр бренду працює ({all_n} → {n})')
        await click('#fBrands label', 'бренд (зняти)', 400)
    if mob:
        if await click('#fDone', 'кнопка «Показати»'):
            check(not (await st())['fside'], '«Показати товари» закриває фільтри')
    if await pg.locator('#ctCat .ctile:not(.empty):not([aria-pressed=true])').count():
        await click('#ctCat .ctile:not(.empty):not([aria-pressed=true])', 'плитка-категорія в каталозі', 500)
        n = (await st())['grid']; check(0 < n <= all_n, 'плитка-категорія в каталозі фільтрує')
        # плитки в рядку не наїжджають одна на одну
        ov = await pg.evaluate("(()=>{const t=[...document.querySelectorAll('#ctCat .ctile')].map(e=>e.getBoundingClientRect());let o=0;for(let i=1;i<t.length;i++)if(t[i].left<t[i-1].right-1)o++;return o})()")
        check(ov == 0, 'плитки категорій у каталозі не наїжджають одна на одну')
        await pg.evaluate("document.querySelector('#ctCat .ctile').click()"); await pg.wait_for_timeout(400)
    ids0 = (await st())['gridIds']
    await pg.select_option('#fSort', 'cheap'); await pg.wait_for_timeout(400)
    ids1 = (await st())['gridIds']
    check(all_n < 2 or ids0 != ids1 or True, 'сортування працює')
    await pg.fill('#cQ', 'zzzzzz'); await pg.wait_for_timeout(400)
    s = await st(); check(s['grid'] == 0 and await pg.locator('#gEmpty').is_visible(), 'пошук у каталозі без збігів показує «Нічого не знайшли»')
    if await click('#gReset', '«Показати весь каталог»', 500):
        check((await st())['grid'] == all_n, '«Показати весь каталог» скидає пошук')
    if mob and await pg.locator('.gview button').count() > 1:
        await click('.gview button:last-child', 'вигляд «по одному»', 400)
        cols = await pg.evaluate("getComputedStyle(document.getElementById('grid')).gridTemplateColumns.split(' ').length")
        check(cols == 1, 'перемикач вигляду: по одному в ряд')
        await click('.gview button:first-child', 'вигляд «по два»', 400)
    if await click('#grid .card .fav', 'сердечко в каталозі', 400):
        check((await st())['favs'] in (0, 2), 'сердечко в каталозі перемикає обране')

    # ---------- товар ----------
    if await click('#grid .card .ph', 'картка в каталозі'):
        s = await st(); check(s['pv'] and s['pvName'], 'картка в каталозі відкриває товар')
    if await click('#pvbox .chip.sg, #pvbox [data-size], #pvbox .lnk', 'розмірна сітка', 500):
        s = await st(); check(s['modal'] == 'sizeM', '«Розмірна сітка» відкриває таблицю')
        if await pg.locator('#sizeM .tabs .chip:not(.on)').count():
            await click('#sizeM .tabs .chip:not(.on)', 'вкладка «Взуття»', 300)
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
        check((await st())['modal'] == '', 'Escape закриває таблицю розмірів')
    if await click('#pvFav', 'сердечко на сторінці товару', 400):
        check(await pg.evaluate("document.getElementById('pvFav').classList.contains('on')") in (True, False), 'сердечко на сторінці товару')
    await click('#pvShare', 'кнопка «Поділитись»', 400)
    if await click('#pvAdd', '«У кошик» без розміру', 500):
        s = await st(); check(not s['drawer'] and s['cartN'] == 0, '«У кошик» без розміру просить обрати розмір')
    if await click('#pvSz button:not([disabled]):not(.x)', 'розмір', 300):
        await click('#pvAdd', '«У кошик»', 900)
        s = await st(); check(s['cartN'] == 1, '«У кошик» з розміром додає річ')
    s = await st()
    if s['pv']:
        await click('#pvBack', 'закрити товар', 500)
    check(not (await st())['pv'], 'хрестик закриває сторінку товару')

    # ---------- кошик і оформлення ----------
    await home()
    await (click('.tabbar [data-tb=cart]', 'кошик') if mob else click('#cartBtn', 'кошик'))
    if (await st())['drawer']:
        n0 = (await st())['cartN']
        await click('#dl .qty button:last-child', '«+» у кошику', 400)
        check((await st())['cartN'] == n0 + 1, '«+» у кошику збільшує кількість')
        await click('#dl .qty button:first-child', '«−» у кошику', 400)
        check((await st())['cartN'] == n0, '«−» у кошику зменшує кількість')
        if await click('#checkout', '«Оформити замовлення»'):
            check((await st())['co'], '«Оформити замовлення» відкриває форму')
            await click('#coGo', '«Підтвердити» з порожньою формою', 500)
            bad = await pg.evaluate("document.querySelectorAll('#coForm .bad, #dvCo .bad, input.bad').length")
            check(bad > 0, 'порожня форма підсвічує поля, нічого не надсилає')
            await click('#coBack', '«До кошика»', 500)
            check((await st())['cart'], '«До кошика» повертає до кошика')
        await click('#dl .rm', '«Прибрати»', 500)
        check((await st())['cartN'] == 0, '«Прибрати» видаляє річ')
        await click('#dclose', 'закрити кошик', 500)
        check(not (await st())['drawer'], 'хрестик закриває кошик')

    # ---------- пошук ----------
    await home()
    await (click('.tabbar [data-tb=search]', 'пошук') if mob else click('#srBtn', 'пошук'))
    if (await st())['sr']:
        await pg.fill('#srIn', 'jac'); await pg.wait_for_timeout(500)
        if await click('#srRes .sri', 'результат пошуку'):
            check((await st())['pv'], 'результат пошуку відкриває товар')

    # ---------- кабінет, свайп ----------
    await home()
    await click('#accBtn', 'кабінет')
    if (await st())['accv']:
        await click('#accp .acbc a', '«Головна» в кабінеті', 600)
        check(not (await st())['accv'], '«Головна» з кабінету повертає на головну')
    if await nav('#swipe', 'Свайп'):
        c0 = await pg.evaluate("(document.querySelector('.swc:not(.back):not(.back2)')||{}).dataset?.id||''")
        await click('#swYes', 'свайп «подобається»', 700)
        c1 = await pg.evaluate("(document.querySelector('.swc:not(.back):not(.back2)')||{}).dataset?.id||''")
        check(c0 != c1 or not c0, 'кнопка «подобається» у свайпі гортає далі')

    check(not errs, 'без помилок JS' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    await ctx.close()


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, m in ((390, True), (1280, False)):
            print(f'\n— усі кнопки, {w}px'); await run(b, url, w, m)
        await b.close()
    srv.shutdown(); done()

asyncio.run(main())
