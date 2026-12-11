"""Спільне для браузерних тестів: локальний сервер з корня репозиторію, Chromium, підробний worker і GitHub."""
import functools, json, os, shutil, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = 'https://mason-orders.eliejahh.workers.dev/**'
FAILS = []


def check(ok, what):
    """Записати перевірку: ✓ або ✗. Тест не зупиняється на першій помилці."""
    print(('  ✓ ' if ok else '  ✗ ') + what)
    if not ok:
        FAILS.append(what)


def done():
    if FAILS:
        print(f'\n{len(FAILS)} перевірок не пройшло')
        sys.exit(1)
    print('\nусе гаразд')


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    """Роздає репозиторій (index.html + assets + data) на випадковому порту."""
    srv = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/'


async def browser(p):
    chrome = shutil.which('google-chrome') or shutil.which('chrome')
    kw = {'args': ['--no-sandbox', '--no-proxy-server']}
    if chrome:
        kw['executable_path'] = chrome
    return await p.chromium.launch(**kw)


async def page(b, url, width=1280, height=900, mobile=False, init=''):
    """Нова сторінка без вступної анімації; збирає помилки JS у page.errs."""
    ctx = await b.new_context(viewport={'width': width, 'height': height}, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    await pg.add_init_script("sessionStorage.setItem('mason_i4','1');" + init)
    await pg.route('https://api.github.com/**', lambda r: r.fulfill(status=404, body='{}'))
    await pg.goto(url)
    await pg.wait_for_timeout(2300)
    return pg


def cors(body, status=200):
    return dict(status=status, content_type='application/json',
                headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'},
                body=json.dumps(body))
