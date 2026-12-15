"""Головна, каталог, товар, кабінет: без помилок JS, шапка не наїжджає на лого, текст читається (контраст ≥ 3)."""
import asyncio, io
from PIL import Image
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
 const R=e=>{const r=e.getBoundingClientRect();return {l:r.left,r:r.right,t:r.top,b:r.bottom}};
 const logo=[...document.querySelectorAll('.hd img')].find(vis);
 const nav=document.querySelector('.hd .nav');const navOk=vis(nav);
 const right=[...document.querySelectorAll('.hd .hact>*')].filter(vis);
 const boxes=[logo,navOk?nav:null,...right].filter(Boolean).map(R);
 let overlap=0;for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){const a=boxes[i],b=boxes[j];if(a.l<b.r-1&&b.l<a.r-1&&a.t<b.b-1&&b.t<a.b-1)overlap++}
 const hd=document.querySelector('.hd').getBoundingClientRect();
 return {logo:!!logo,overlap,inside:boxes.every(x=>x.l>=-1&&x.r<=innerWidth+1),overflow:document.documentElement.scrollWidth>innerWidth+1}})()"""


async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await browser(p)
        for w, mob in ((390, True), (1024, False), (1200, False), (1366, False), (1440, False)):
            print(f'\n— ширина {w}px')
            pg = await page(b, url, w, 844 if mob else 900, mob, init="localStorage.setItem('mason_acc',JSON.stringify({t:'c'.repeat(64),nick:'test'}))")
            await pg.evaluate("document.querySelectorAll('.admb').forEach(e=>{e.hidden=false;e.style.display=''})")
            h = await pg.evaluate(HEADER)
            check(h['logo'], 'лого в шапці видно')
            check(h['overlap'] == 0, f"лого, меню й кнопки в шапці не наїжджають одне на одне (перетинів: {h['overlap']})")
            check(h['inside'], 'усе в шапці вміщається в ширину екрана')
            check(not h['overflow'], 'немає горизонтальної прокрутки')
            # поява при прокрутці не повинна міняти вигляд елементів (так зламався блок «Пиши нам»)
            H = await pg.evaluate('document.documentElement.scrollHeight')
            for y in range(0, H, 600):
                await pg.evaluate(f'scrollTo(0,{y})'); await pg.wait_for_timeout(60)
            await pg.wait_for_timeout(900)
            diff = await pg.evaluate(r"""(()=>{const P=['backgroundColor','backgroundImage','paddingTop','paddingLeft','borderTopLeftRadius','boxShadow','width'];const out=[];
              for(const e of document.querySelectorAll('.rv.in,.split.in')){const a=P.map(k=>getComputedStyle(e)[k]);e.classList.remove('in');
               const b=P.map(k=>getComputedStyle(e)[k]);e.classList.add('in');const d=P.filter((k,i)=>a[i]!==b[i]);if(d.length)out.push((e.id?'#'+e.id:e.tagName.toLowerCase()+'.'+[...e.classList].join('.'))+': '+d.join(','))}
              return out.slice(0,6)})()""")
            check(not diff, 'поява при прокрутці не міняє вигляд блоків' + ('' if not diff else ': ' + '; '.join(diff)))
            hidden = await pg.evaluate("[...document.querySelectorAll('.rv:not(.in)')].filter(e=>{const r=e.getBoundingClientRect();return r.top<innerHeight&&r.bottom>0&&e.offsetParent}).length")
            check(hidden == 0, f'після прокрутки нічого не лишилось невидимим ({hidden})')
            # блок, до якого догорнули, видно повністю швидко — інакше прокрутка здається «лаганою»
            await pg.evaluate('scrollTo(0,0)'); await pg.wait_for_timeout(200)
            await pg.reload(); await pg.wait_for_timeout(1200)
            slow = await pg.evaluate(r"""(async()=>{const t=document.querySelector('#cats,.ctiles,.faq,.spig');if(!t)return ['нема блоку'];
              t.scrollIntoView({block:'center'});await new Promise(r=>setTimeout(r,650));
              return [...document.querySelectorAll('.rv')].filter(e=>{const r=e.getBoundingClientRect();return e.offsetParent&&r.top<innerHeight*.85&&r.bottom>0&&+getComputedStyle(e).opacity<.97}).slice(0,4).map(e=>(e.className+'').slice(0,40)+' '+(+getComputedStyle(e).opacity).toFixed(2))})()""")
            check(not slow, 'блок на екрані видно повністю за 0,65 с після прокрутки' + ('' if not slow else ': ' + '; '.join(slow)))
            if mob:
                spot = await pg.evaluate("[...document.querySelectorAll('.card,.ctile,.splt')].filter(e=>getComputedStyle(e,'::after').content!=='none').length")
                check(spot == 0, f'на телефоні немає підсвітки під мишкою, яка гальмує прокрутку ({spot})')
            plus = await pg.evaluate(r"""(()=>{const bad=[];const I=(a,b)=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom;
              document.querySelectorAll('.card').forEach(c=>{if(!c.offsetParent)return;const a=c.querySelector('.add'),p=c.querySelector('.pr'),z=c.querySelector('.szs'),n=c.querySelector('.nm');if(!a||!p)return;
               const A=a.getBoundingClientRect(),P=p.getBoundingClientRect();
               if(z&&z.offsetParent&&I(A,z.getBoundingClientRect()))bad.push(c.dataset.id+': «+» на розмірах');
               if(n&&I(A,n.getBoundingClientRect()))bad.push(c.dataset.id+': «+» на назві');
               if(I(A,P))bad.push(c.dataset.id+': «+» на ціні');
               const cy=A.top+A.height/2;if(cy<P.top-4||cy>P.bottom+4)bad.push(c.dataset.id+': «+» не в рядку з ціною')});return bad.slice(0,5)})()""")
            # хрестик «+» рівно посередині кола (міряємо по пікселях знімка кнопки)
            add = pg.locator('.card .add').first
            if await add.count() and await add.is_visible():
                await add.scroll_into_view_if_needed(); await pg.wait_for_timeout(1000)
                im = Image.open(io.BytesIO(await add.screenshot())).convert('RGB'); bw, bh = im.size
                pts = [(x, y) for x in range(bw) for y in range(bh) if min(im.getpixel((x, y))) > 200]
                if pts:
                    cx = sum(x for x, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
                    off = max(abs(cx - (bw - 1) / 2), abs(cy - (bh - 1) / 2))
                    check(off <= 1.5, f'хрестик «+» посередині кнопки (зсув {off:.1f} px)')
                await pg.evaluate('scrollTo(0,0)')
            check(not plus, '«+» на картках у рядку з ціною й ні на що не налазить' + ('' if not plus else ': ' + '; '.join(plus)))
            await pg.evaluate('scrollTo(0,0)')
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
            dup = await pg.evaluate("(()=>{const c={};document.querySelectorAll('[id]').forEach(e=>c[e.id]=(c[e.id]||0)+1);return Object.keys(c).filter(k=>c[k]>1)})()")
            check(not dup, 'кожен id на сторінці один (однакові id ламають переходи з меню)' + ('' if not dup else ': ' + ', '.join(dup[:5])))
            check(not pg.errs, 'без помилок JS' + ('' if not pg.errs else ': ' + '; '.join(pg.errs[:3])))
            await pg.context.close()
        await b.close()
    srv.shutdown()
    done()

asyncio.run(main())
