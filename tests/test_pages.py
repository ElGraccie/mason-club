"""Головна, каталог, товар, кабінет: без помилок JS, шапка не наїжджає на лого, текст читається (контраст ≥ 3)."""
import asyncio
from playwright.async_api import async_playwright
from web import serve, browser, page, check, done

CONTRAST = r"""(()=>{
const lum=c=>{const m=c.match(/[\d.]+/g);if(!m)return null;const [r,g,b,a=1]=m.map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return {L:.2126*f(r)+.7152*f(g)+.0722*f(b),a:+a}};
const bgOf=el=>{for(let e=el;e;e=e.parentElement){const cs=getComputedStyle(e);if(cs.backgroundImage&&cs.backgroundImage!=='none'&&!cs.backgroundImage.startsWith('url'))return {img:1};const b=lum(cs.backgroundColor);if(b&&b.a>.5)return {L:b.L}}return {L:1}};
const out=[];for(const el of document.querySelectorAll('body *')){
 if(![...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>1))continue;
 const r=el.getBoundingClientRect();if(r.width<2||r.height<2||r.bottom<0||r.top>innerHeight)continue;
 const cs=getComputedStyle(el);if(cs.visibility==='hidden'||+cs.opacity<.2)continue;
 const fg=lum(cs.color);if(!fg||(cs.webkitTextFillColor||'').includes('rgba(0, 0, 0, 0)'))continue;
 const bg=bgOf(el);if(bg.img)continue;const cr=(Math.max(fg.L,bg.L)+.05)/(Math.min(fg.L,bg.L)+.05);
 if(cr<3)out.push(cr.toFixed(2)+' '+el.tagName+'.'+String(el.className).slice(0,30)+' «'+el.textContent.trim().slice(0,30)+'»')}
return out})()"""

HEADER = r"""(()=>{const vis=e=>e&&e.offsetParent!==null&&e.getBoundingClientRect().width>0;
 const nav=[...document.querySelectorAll('.hd .nav a')].filter(vis).pop();
 const logo=[...document.querySelectorAll('.hd img')].find(vis);
 const right=[...document.querySelectorAll('.hd .admb,.hd #accBtn,.hd button')].filter(vis).filter(e=>logo&&e.getBoundingClientRect().left>logo.getBoundingClientRect().left);
 const L=logo&&logo.getBoundingClientRect();const firstR=right.length?Math.min(...right.map(e=>e.getBoundingClientRect().left)):1e9;
 return {navRight:nav?nav.getBoundingClientRect().right:0,logoL:L?L.left:0,logoR:L?L.right:0,firstR,overflow:document.documentElement.scrollWidth>innerWidth+1}})()"""


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, mob in ((390, True), (1024, False), (1200, False), (1366, False), (1440, False)):
            print(f'\n— ширина {w}px')
            pg = await page(b, url, w, 844 if mob else 900, mob, init="localStorage.setItem('mason_acc',JSON.stringify({t:'c'.repeat(64),nick:'test'}))")
            await pg.evaluate("document.querySelectorAll('.admb').forEach(e=>{e.hidden=false;e.style.display=''})")
            h = await pg.evaluate(HEADER)
            check(h['logoL'] > 0, 'лого в шапці видно')
            check(h['navRight'] <= h['logoL'] - 8, f"меню не наїжджає на лого ({round(h['navRight'])} < {round(h['logoL'])})")
            check(h['firstR'] >= h['logoR'] + 8, f"кнопки справа не наїжджають на лого ({round(h['logoR'])} < {round(h['firstR'])})")
            check(not h['overflow'], 'немає горизонтальної прокрутки')
            if w in (390, 1440):
                bad = []
                H = await pg.evaluate('document.documentElement.scrollHeight')
                for y in range(0, H, 800):
                    await pg.evaluate(f'scrollTo(0,{y})'); await pg.wait_for_timeout(150)
                    bad += await pg.evaluate(CONTRAST)
                pid = await pg.evaluate("(document.querySelector('[data-id]')||{}).dataset?.id||''")
                for name, js in (('каталог', 'goCatalog()'), ('кабінет', "document.getElementById('accBtn').click()"), ('товар', f"openProduct('{pid}')")):
                    await pg.evaluate('scrollTo(0,0)'); await pg.evaluate(js); await pg.wait_for_timeout(1000)
                    bad += [name + ': ' + x for x in await pg.evaluate(CONTRAST)]
                    await pg.evaluate("typeof closeProduct==='function'&&closeProduct();document.querySelector('.hd .hb')&&document.querySelector('.hd .hb').click()")
                    await pg.wait_for_timeout(300)
                bad = sorted(set(bad))
                check(not bad, 'текст читається всюди' + ('' if not bad else ':\n      ' + '\n      '.join(bad[:15])))
            check(not pg.errs, 'без помилок JS' + ('' if not pg.errs else ': ' + '; '.join(pg.errs[:3])))
            await pg.context.close()
        await b.close()
    srv.shutdown()
    done()

asyncio.run(main())
