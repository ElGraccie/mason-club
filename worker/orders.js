/*
 * Mason Club — обробник замовлень (Cloudflare Worker).
 * Сайт надсилає сюди замовлення, а цей код пересилає його менеджеру в Telegram.
 * Ключ бота зберігається тільки тут, у налаштуваннях Cloudflare, тому на сайті його ніхто не побачить.
 *
 * Що потрібно в Settings → Variables and Secrets:
 *   BOT_TOKEN  (Secret) — ключ бота від @BotFather
 *   CHAT_ID    (Text)   — куди слати замовлення; відкрий адресу цього обробника в браузері, і він підкаже число
 */
const MAX_ITEMS = 30;

export default {
  async fetch(request, env) {
    const cors = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    const json = (body, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { ...cors, 'Content-Type': 'application/json; charset=utf-8' } });

    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (request.method === 'GET') return setupPage(env, cors);
    if (request.method !== 'POST') return json({ ok: false, error: 'method' }, 405);

    let o;
    try { o = await request.json(); } catch { return json({ ok: false, error: 'bad_json' }, 400); }
    if (!o || typeof o !== 'object') return json({ ok: false, error: 'bad_json' }, 400);
    if (o.np) return novaPoshta(o.np, env, json); // підказки міст і відділень, якщо браузер не дістає до Нової Пошти напряму
    if (!env.BOT_TOKEN || !env.CHAT_ID) return json({ ok: false, error: 'not_configured' }, 503);
    if (o.hp) return json({ ok: true, id: 'MC-0000' }); // пастка для ботів: людина це поле не бачить

    const str = (v, n) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
    const name = str(o.name, 80), phone = str(o.phone, 24), tg = str(o.tg, 40);
    const city = str(o.city, 60), branch = str(o.branch, 80), comment = String(o.comment ?? '').trim().slice(0, 500);
    const test = o.test === true;
    const id = /^MC-[A-Z0-9]{4,8}$/.test(o.id) ? o.id : 'MC-' + Math.random().toString(36).slice(2, 7).toUpperCase();
    const items = (Array.isArray(o.items) ? o.items : []).slice(0, MAX_ITEMS).map((x) => ({
      n: str(x && x.n, 80), b: str(x && x.b, 40), s: str(x && x.s, 12),
      q: Math.max(1, Math.min(99, Math.round(+(x && x.q)) || 1)), p: Math.max(0, Math.round(+(x && x.p)) || 0),
    })).filter((x) => x.n);

    if (!test && (!name || phone.replace(/\D/g, '').length < 10 || !tg || !city || !branch || !items.length))
      return json({ ok: false, error: 'missing_fields' }, 400);

    const e = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    const money = (n) => n.toLocaleString('uk-UA').replace(/ /g, ' ') + ' ₴';
    const total = items.reduce((a, x) => a + x.p * x.q, 0);
    const nick = /^@?[A-Za-z][A-Za-z0-9_]{4,31}$/.test(tg) ? tg.replace(/^@/, '') : '';
    const lines = [
      test ? '<b>Тестове замовлення</b> — так виглядатимуть справжні.' : `<b>Нове замовлення ${e(id)}</b>`,
      '',
      `<b>Ім’я:</b> ${e(name || '—')}`,
      `<b>Телефон:</b> ${e(phone || '—')}`,
      `<b>Telegram:</b> ${nick ? `<a href="https://t.me/${e(nick)}">@${e(nick)}</a>` : e(tg || '—')}`,
      `<b>Нова Пошта:</b> ${e(city || '—')}, ${e(branch || '—')}`,
      comment ? `<b>Коментар:</b> ${e(comment)}` : '',
      '',
      '<b>Товари:</b>',
      ...items.map((x, i) => `${i + 1}. ${e(x.n)}${x.b ? ` (${e(x.b)})` : ''} — розмір ${e(x.s || '—')} × ${x.q} — ${money(x.p * x.q)}`),
      '',
      `<b>Разом:</b> ${money(total)}`,
      'Передплата 100 ₴, решта при отриманні.',
    ].filter((l, i, a) => !(l === '' && a[i - 1] === ''));

    const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_id: env.CHAT_ID, text: lines.join('\n'), parse_mode: 'HTML', disable_web_page_preview: true }),
    });
    const tgRes = await r.json().catch(() => ({}));
    if (!r.ok || !tgRes.ok) return json({ ok: false, error: 'telegram', detail: tgRes.description || r.status }, 502);
    return json({ ok: true, id });
  },
};

/* Нова Пошта: тільки пошук міст і відділень. NP_KEY (ключ API Нової Пошти) — необов'язковий */
const NP_METHODS = {
  searchSettlements: ['CityName', 'Limit', 'Page'],
  getWarehouses: ['CityRef', 'SettlementRef', 'FindByString', 'Limit', 'Page', 'Language', 'TypeOfWarehouseRef'],
};
async function novaPoshta(q, env, json) {
  const keys = NP_METHODS[q && q.method];
  if (!keys) return json({ success: false, error: 'method' }, 400);
  const props = {};
  for (const k of keys) if (q.props && q.props[k] != null) props[k] = String(q.props[k]).slice(0, 100);
  const r = await fetch('https://api.novaposhta.ua/v2.0/json/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ apiKey: env.NP_KEY || '', modelName: 'Address', calledMethod: q.method, methodProperties: props }),
  });
  const d = await r.json().catch(() => ({}));
  return json({ success: !!d.success, data: Array.isArray(d.data) ? d.data : [] });
}

/* Сторінка для налаштування: показує, чи все підключено, і підказує CHAT_ID */
async function setupPage(env, cors) {
  const page = (body) =>
    new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mason Club — замовлення</title><body style="font:16px/1.5 system-ui;max-width:560px;margin:40px auto;padding:0 16px">${body}</body>`,
      { headers: { ...cors, 'Content-Type': 'text/html; charset=utf-8' } });
  if (!env.BOT_TOKEN) return page('<h2>Майже готово</h2><p>Додай секрет <b>BOT_TOKEN</b> (ключ бота від @BotFather) у Settings → Variables and Secrets і онови цю сторінку.</p>');
  if (env.CHAT_ID) return page('<h2>Обробник замовлень працює ✓</h2><p>Встав адресу цієї сторінки в адмінці сайту: вкладка «Замовлення».</p>');
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/getUpdates`);
  const d = await r.json().catch(() => ({}));
  if (!d.ok) return page('<h2>Ключ бота не підходить</h2><p>Перевір <b>BOT_TOKEN</b>: скопіюй його з @BotFather ще раз.</p>');
  const seen = new Map();
  for (const u of d.result || []) {
    const c = (u.message || u.edited_message || u.channel_post || {}).chat;
    if (c) seen.set(c.id, c.username ? '@' + c.username : c.title || c.first_name || '');
  }
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  if (!seen.size) return page('<h2>Ще один крок</h2><p>З акаунта менеджера відкрий свого бота в Telegram, натисни <b>Start</b> (або напиши будь-що) і онови цю сторінку.</p>');
  return page('<h2>Знайшов, хто писав боту</h2><p>Скопіюй число навпроти акаунта менеджера і додай його як змінну <b>CHAT_ID</b>:</p><ul>' +
    [...seen].map(([id, who]) => `<li><b>${esc(who)}</b> — <code style="font-size:18px">${id}</code></li>`).join('') + '</ul>');
}
