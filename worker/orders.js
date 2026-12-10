/*
 * Mason Club — обробник замовлень (Cloudflare Worker).
 *
 * Що вміє:
 *  - приймає замовлення з сайту і надсилає менеджеру в Telegram з кнопками статусу;
 *  - перевіряє ціни, розміри й наявність за каталогом сайту (data/shop.json);
 *  - захищає від спаму: невидима перевірка Cloudflare Turnstile і ліміт замовлень з однієї адреси;
 *  - веде журнал замовлень (для таблиці в адмінці), якщо підключене сховище KV;
 *  - публікує новий товар у канал за командою з адмінки;
 *  - підказує міста й відділення Нової Пошти, якщо браузер покупця не дістає до неї напряму;
 *  - кабінет покупця: вхід через цього ж бота в Telegram (код або автопідтвердження), свої замовлення зі статусом і ТТН,
 *    сповіщення в Telegram, коли проданий розмір знову з'явиться; позначка «картка клієнта −5%» на повторних замовленнях (потрібне сховище KV).
 *
 * Налаштування (Settings → Variables and Secrets / Bindings):
 *   BOT_TOKEN         Secret   ключ бота від @BotFather (обов'язково)
 *   CHAT_ID           Text     куди слати замовлення; відкрий адресу обробника в браузері, і він підкаже число
 *   TURNSTILE_SECRET  Secret   секретний ключ Turnstile (необов'язково, вмикає захист від спаму)
 *   CHANNEL_ID        Text     канал для автопостів (необов'язково, за замовчуванням @themasonclub)
 *   NP_KEY            Secret   ключ API Нової Пошти (необов'язково)
 *   GH_TOKEN          Secret   ключ GitHub з доступом Contents: Read and write до mason-club — для автоматичної наявності (необов'язково)
 *   ALLOWED_ORIGINS   Text     додаткові сайти, з яких можна слати запити, через кому (необов'язково; elgraccie.github.io дозволено завжди)
 *   ORDERS            KV-сховище (Bindings → KV namespace) — журнал замовлень і ліміт спаму (необов'язково)
 */
const REPO = 'ElGraccie/mason-club';
const SHOP_URL = `https://raw.githubusercontent.com/${REPO}/main/data/shop.json`;
const SITE_URL = 'https://elgraccie.github.io/mason-club/';
const MAX_ITEMS = 30;
const RATE_MAX = 5;             // замовлень з однієї адреси
const RATE_WINDOW = 10 * 60;    // за 10 хвилин
const KEEP = 180 * 24 * 3600;   // журнал зберігається 180 днів

/* запити з браузера приймаються тільки з сайту магазину */
const SITE_ORIGINS = ['https://elgraccie.github.io'];
const originOk = (origin, env) => !!origin && [...SITE_ORIGINS, ...String(env.ALLOWED_ORIGINS || '').split(',').map((s) => s.trim()).filter(Boolean)].includes(origin);
const CORS = {
  'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, X-GH-Token',
  'Access-Control-Max-Age': '86400',
};
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, 'Content-Type': 'application/json; charset=utf-8' } });
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const str = (v, n) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
const money = (n) => Math.round(n).toLocaleString('uk-UA').replace(/ /g, ' ') + ' ₴';
const kyivTime = (ts = Date.now()) =>
  new Date(ts).toLocaleString('uk-UA', { timeZone: 'Europe/Kyiv', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

/* ліміти в пам'яті обробника: без витрат на сховище, приблизні, але відсікають масові запити */
const hits = new Map();
function tooMany(key, max, windowMs) {
  const now = Date.now(), h = hits.get(key);
  if (!h || h.reset < now) { hits.set(key, { n: 1, reset: now + windowMs }); if (hits.size > 5000) hits.clear(); return false; }
  h.n++;
  return h.n > max;
}
const maskIp = (ip) => String(ip || '?').replace(/(\d+\.\d+)\.\d+\.\d+$/, '$1.x.x').replace(/^([0-9a-f]+:[0-9a-f]+:).*$/i, '$1…');

/* сповіщення менеджеру про підозрілу активність: не частіше одного разу на 30 хвилин для кожного виду */
async function alert(env, kind, text, ip) {
  console.log(JSON.stringify({ alert: kind, ip: maskIp(ip), text }));
  if (!env.BOT_TOKEN || !env.CHAT_ID) return;
  if (env.ORDERS) {
    const k = `a:${kind}`;
    if (await env.ORDERS.get(k)) return;
    await env.ORDERS.put(k, '1', { expirationTtl: 1800 });
  } else if (tooMany(`alert:${kind}`, 1, 30 * 60 * 1000)) return;
  await tg(env, 'sendMessage', { chat_id: env.CHAT_ID, text: `⚠️ <b>Обробник замовлень</b>\n${esc(text)}\nАдреса: ${esc(maskIp(ip))}\n\nПодібні сповіщення приходять не частіше разу на 30 хв.`, parse_mode: 'HTML' }).catch(() => {});
}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get('Origin') || '';
    const allowed = originOk(origin, env);
    const res = await route(request, env, ctx, origin, allowed);
    try {
      res.headers.delete('Access-Control-Allow-Origin');
      if (allowed) res.headers.set('Access-Control-Allow-Origin', origin);
      res.headers.set('Vary', 'Origin');
      res.headers.set('X-Content-Type-Options', 'nosniff');
      res.headers.set('Referrer-Policy', 'no-referrer');
    } catch (_) {}
    return res;
  },
  /* Якщо Telegram не може підключити кнопки напряму (вебхук), обробник сам щохвилини забирає натискання.
     Для цього: Settings → Triggers → Cron Triggers → Add → кожну хвилину (* * * * *). */
  async scheduled(event, env, ctx) {
    ctx.waitUntil(pollTelegram(env));
  },
};

async function route(request, env, ctx, origin, allowed) {
    const url = new URL(request.url);
    const ip = request.headers.get('CF-Connecting-IP') || '';
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    try {
      if (url.pathname === '/tg') return await telegramUpdate(request, env);
      if (request.method === 'GET') {
        if (url.pathname === '/orders') return await listOrders(request, env, ctx);
        if (url.searchParams.has('hook')) return await connectButtons(url, env);
        return await setupPage(url, env);
      }
      if (request.method !== 'POST') return json({ ok: false, error: 'method' }, 405);
      let o;
      try { o = await request.json(); } catch { return json({ ok: false, error: 'bad_json' }, 400); }
      if (!o || typeof o !== 'object') return json({ ok: false, error: 'bad_json' }, 400);
      if (o.np) {
        // підказки Нової Пошти — тільки для сайту магазину і з лімітом
        if (!allowed) return json({ success: false, error: 'origin' }, 403);
        if (tooMany(`np:${ip}`, 120, 10 * 60 * 1000)) {
          ctx.waitUntil(alert(env, 'np', 'Дуже багато запитів підказок Нової Пошти з однієї адреси — схоже на автоматичні запити.', ip));
          return json({ success: false, error: 'rate' }, 429);
        }
        return await novaPoshta(o.np, env);
      }
      if (o.post) return await channelPost(o.post, request, env, ctx, ip);
      if (o.notify) return await notifyBack(o.notify, request, env);
      if (o.del) return await deleteOrder(o.del, request, env);
      if (o.asacc) return await adminAccount(o.asacc, request, env, ctx, ip);
      if (o.acc) {
        if (!allowed) return json({ ok: false, error: 'origin' }, 403);
        if (tooMany(`acc:${ip}`, 90, 10 * 60 * 1000)) return json({ ok: false, error: 'rate' }, 429);
        return await account(o.acc, env);
      }
      if (origin && !allowed) {
        ctx.waitUntil(alert(env, 'origin', `Спроба надіслати замовлення з чужого сайту: ${str(origin, 80)}`, ip));
        return json({ ok: false, error: 'origin' }, 403);
      }
      return await newOrder(o, request, env, ctx);
    } catch (e) {
      console.log(JSON.stringify({ error: String(e && e.message || e).slice(0, 300) }));
      return json({ ok: false, error: 'server' }, 500);
    }
}

async function pollTelegram(env) {
  if (!env.BOT_TOKEN || !env.CHAT_ID) return 0;
  const d = await tg(env, 'getUpdates', { timeout: 0, limit: 100, allowed_updates: ['message', 'callback_query'] });
  if (!d.ok || !Array.isArray(d.result) || !d.result.length) return 0; // помилка 409 = кнопки вже працюють через вебхук
  let last = 0;
  for (const u of d.result) { last = Math.max(last, u.update_id); try { await handleUpdate(u, env); } catch (_) {} }
  await tg(env, 'getUpdates', { offset: last + 1, limit: 1, timeout: 0 }); // позначити оброблені
  return d.result.length;
}

/* ---------- Telegram ---------- */
async function tg(env, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  return r.json().catch(() => ({ ok: false, description: 'bad response' }));
}
async function hookSecret(env) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('mason:' + env.BOT_TOKEN));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 48);
}
const STATUS = {
  new: '🆕 Нове',
  ok: '✅ Підтверджено',
  sent: '📦 Відправлено',
  no: '❌ Скасовано',
};
/* кнопки під замовленням: статус зверху, дії нижче; нік покупця й ТТН зберігаються в самих кнопках */
function keyboard(st, nick, ttn, when) {
  const rows = [];
  if (nick) rows.push([{ text: `✉️ Написати @${nick}`, url: `https://t.me/${nick}` }]);
  if (st !== 'new') rows.push([{ text: `${STATUS[st]}${when ? ' · ' + when : ''}`, callback_data: 'noop' }]);
  if (ttn) rows.push([{ text: `🔎 ТТН ${ttn}`, url: `https://novaposhta.ua/tracking/?cargo_number=${ttn}` }]);
  if (st === 'new') rows.push([{ text: '✅ Підтвердити', callback_data: 's:ok' }, { text: '❌ Скасувати', callback_data: 's:no' }]);
  if (st === 'new' || st === 'ok') rows.push([{ text: '📦 Відправлено', callback_data: 's:sent' }]);
  if (st === 'ok') rows.push([{ text: '❌ Скасувати', callback_data: 's:no' }]);
  if (st === 'sent' && !ttn) rows.push([{ text: 'ℹ️ Відповідай на це повідомлення номером ТТН', callback_data: 'noop' }]);
  if (st === 'sent' || st === 'no') rows.push([{ text: '↩️ Змінити статус', callback_data: 's:back' }]);
  return { inline_keyboard: rows };
}
function readKeyboard(markup) {
  let nick = '', ttn = '', st = 'new';
  for (const row of (markup && markup.inline_keyboard) || []) for (const b of row) {
    for (const [k, label] of Object.entries(STATUS)) if (b.callback_data === 'noop' && String(b.text).startsWith(label)) st = k;
    const m1 = /^https:\/\/t\.me\/([A-Za-z0-9_]+)$/.exec(b.url || ''); if (m1) nick = m1[1];
    const m2 = /cargo_number=(\d+)/.exec(b.url || ''); if (m2) ttn = m2[1];
  }
  return { nick, ttn, st };
}

async function telegramUpdate(request, env) {
  if (!env.BOT_TOKEN || request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== await hookSecret(env)) return new Response('no', { status: 403 });
  const u = await request.json().catch(() => ({}));
  await handleUpdate(u, env);
  return new Response('ok');
}

async function handleUpdate(u, env) {
  const chatOk = (c) => c && String(c.id) === String(env.CHAT_ID);
  if (u.message && u.message.chat && u.message.chat.type === 'private' && /^\/start\b/.test(String(u.message.text || ''))) {
    await botStart(u.message, env);
    return;
  }

  const cq = u.callback_query;
  if (cq && cq.message && chatOk(cq.message.chat)) {
    const m = /^s:(ok|no|sent|back)$/.exec(cq.data || '');
    if (!m) { await tg(env, 'answerCallbackQuery', { callback_query_id: cq.id }); return; }
    const cur = readKeyboard(cq.message.reply_markup), { nick, ttn } = cur;
    const st = m[1] === 'back' ? (cur.st === 'sent' ? 'ok' : 'new') : m[1];
    await tg(env, 'editMessageReplyMarkup', {
      chat_id: cq.message.chat.id, message_id: cq.message.message_id,
      reply_markup: keyboard(st, nick, st === 'sent' ? ttn : '', kyivTime()),
    });
    const stock = await saveStatus(env, cq.message.message_id, { st, ...(st === 'sent' ? {} : { ttn: '' }) });
    await tg(env, 'answerCallbackQuery', { callback_query_id: cq.id, text: STATUS[st] + (stock || '') });
    return;
  }

  const msg = u.message;
  if (msg && msg.chat && typeof msg.text === 'string') await ttnMessage(msg, chatOk(msg.chat), env);
}

/* ---------- ТТН з Telegram ----------
   Приймається: відповідь на повідомлення із замовленням з 14 цифрами
   або звичайне повідомлення «MC-XXXXX 20451234567890» у чаті замовлень.
   Бот завжди відповідає: що прив'язав або чому не вийшло. */
async function ttnMessage(msg, inOrdersChat, env) {
  const raw = String(msg.text || '');
  if (/^\//.test(raw)) return;
  const idm = /\bMC-[A-Z0-9]{4,8}\b/i.exec(raw);
  const orderId = idm ? idm[0].toUpperCase() : '';
  const digits = raw.replace(idm ? idm[0] : '', ' ').replace(/[\s-]+/g, '');
  const runs = digits.match(/\d+/g) || [];
  const ttn = (runs.find((r) => r.length === 14) || '');
  const longest = runs.reduce((a, r) => (r.length > a.length ? r : a), '');
  const phone = /^(380|0)\d{9}$/.test(longest);
  const looksTtn = longest.length >= 10 && longest.length <= 20 && !phone;
  const replyBot = msg.reply_to_message && msg.reply_to_message.from && msg.reply_to_message.from.is_bot;
  const say = (text) => tg(env, 'sendMessage', { chat_id: msg.chat.id, reply_to_message_id: msg.message_id, allow_sending_without_reply: true, text });

  if (!inOrdersChat) {
    // хтось пише боту ТТН не там, куди приходять замовлення
    if (msg.chat.type === 'private' && (ttn || orderId)) await say('ТТН приймаю тільки в чаті, куди приходять замовлення: там натисни «Відповісти» на повідомлення із замовленням і надішли номер.');
    return;
  }
  if (!ttn) {
    if ((replyBot || orderId) && looksTtn) await say(`Не схоже на ТТН Нової Пошти: тут ${longest.length} цифр, а має бути 14. Перевір номер і надішли ще раз.`);
    else if (orderId && !longest) await say(`Бачу замовлення ${orderId}, але не бачу ТТН. Надішли так: ${orderId} 20451234567890`);
    return;
  }
  // знайти замовлення: за відповіддю або за номером MC-…
  let rec = null, key = '';
  if (env.ORDERS) {
    if (replyBot) key = (await env.ORDERS.get(`m:${msg.reply_to_message.message_id}`)) || '';
    if (!key && orderId) key = await findOrderKey(env, orderId);
    if (key) rec = await env.ORDERS.get(key, 'json');
  }
  if (!rec && !replyBot) {
    await say(orderId
      ? `Не знайшов замовлення ${orderId} у журналі. Перевір номер або натисни «Відповісти» на повідомлення із замовленням і надішли ТТН.`
      : 'Не знаю, до якого замовлення цей ТТН. Натисни «Відповісти» на повідомлення із замовленням і надішли номер — або напиши номер замовлення разом з ТТН, наприклад: MC-7K2QF ' + ttn);
    return;
  }
  const msgId = rec && rec.msg ? rec.msg : replyBot ? msg.reply_to_message.message_id : 0;
  let nick = rec && rec.tg ? normNick(rec.tg) : '';
  if (!nick && replyBot && msgId === msg.reply_to_message.message_id) nick = readKeyboard(msg.reply_to_message.reply_markup).nick;
  if (msgId) {
    await tg(env, 'editMessageReplyMarkup', { chat_id: env.CHAT_ID, message_id: msgId, reply_markup: keyboard('sent', nick, ttn, kyivTime()) }).catch(() => {});
  }
  const saved = msgId ? await saveStatus(env, msgId, { st: 'sent', ttn }) : undefined;
  await tg(env, 'setMessageReaction', { chat_id: msg.chat.id, message_id: msg.message_id, reaction: [{ type: 'emoji', emoji: '👍' }] }).catch(() => {});
  const nice = ttn.replace(/(\d{4})(?=\d)/g, '$1 ');
  if (saved === undefined) await say(`ТТН ${nice} додав до повідомлення, але цього замовлення немає в журналі сайту (тестове або дуже старе) — у кабінеті покупця ТТН не з'явиться.`);
  else await say(`✅ ТТН ${nice} прив'язано до ${rec ? rec.id : 'замовлення'}${nick ? ` (@${nick})` : ''}. Статус «Відправлено» — покупець бачить номер і трекінг у кабінеті на сайті.${saved || ''}`);
}
async function findOrderKey(env, id) {
  let cursor;
  for (let page = 0; page < 5; page++) {
    const r = await env.ORDERS.list({ prefix: 'o:', limit: 200, cursor });
    const k = r.keys.find((x) => x.name.endsWith(':' + id));
    if (k) return k.name;
    if (r.list_complete || !r.cursor) break;
    cursor = r.cursor;
  }
  return '';
}

/* ---------- журнал замовлень (KV) ---------- */
const orderKey = (ts, id) => `o:${String(9999999999999 - ts).padStart(13, '0')}:${id}`;
async function saveStatus(env, messageId, patch) {
  if (!env.ORDERS) return;
  const key = await env.ORDERS.get(`m:${messageId}`);
  if (!key) return;
  const { value, metadata } = await env.ORDERS.getWithMetadata(key);
  if (!value) return;
  const o = JSON.parse(value);
  Object.assign(o, patch, { changed: Date.now() });
  // наявність: підтверджене або відправлене замовлення займає свої розміри на сайті, скасоване — звільняє
  let stock = '';
  const want = o.st === 'ok' || o.st === 'sent';
  if (env.GH_TOKEN && want !== !!o.reserved) {
    try {
      // знімаємо тільки ті позначки, які поставило саме це замовлення
      const done = await markSold(env, want ? (o.items || []) : (o.marked || []), want, o.id);
      o.reserved = want;
      o.marked = want ? done : [];
      stock = done.length ? (want ? ' · на сайті позначено «продано»' : ' · розміри знову в наявності') : '';
    } catch (_) { stock = ' · наявність на сайті не оновилась'; }
  }
  await env.ORDERS.put(key, JSON.stringify(o), { expirationTtl: KEEP, metadata: { ...(metadata || {}), st: o.st, ttn: o.ttn || '' } });
  return stock;
}

/* ---------- наявність на сайті: data/shop.json у репозиторії ---------- */
const b64dec = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, '')), (c) => c.charCodeAt(0)));
function b64enc(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
async function markSold(env, items, sold, orderId) {
  const api = `https://api.github.com/repos/${REPO}/contents/data/shop.json`;
  const headers = { Authorization: `Bearer ${env.GH_TOKEN}`, Accept: 'application/vnd.github+json', 'User-Agent': 'mason-orders', 'X-GitHub-Api-Version': '2022-11-28' };
  for (let attempt = 0; attempt < 4; attempt++) {
    const r = await fetch(`${api}?ref=main`, { headers });
    if (!r.ok) throw new Error('gh ' + r.status);
    const file = await r.json();
    const shop = JSON.parse(b64dec(file.content));
    const products = shop.products || {};
    const changed = [];
    for (const x of items) {
      const p = x && x.id && products[x.id];
      if (!p) continue;
      const sizes = Array.isArray(p.s) ? p.s : [];
      const k = sizes.length ? x.s : '*';
      if (sizes.length && !sizes.includes(k)) continue;
      const so = Array.isArray(p.so) ? p.so : [];
      if (sold && !so.includes(k)) { p.so = [...so, k]; changed.push({ id: x.id, s: x.s, label: `${p.n}${k === '*' ? '' : ' ' + k}` }); }
      if (!sold && so.includes(k)) { p.so = so.filter((s) => s !== k); changed.push({ id: x.id, s: x.s, label: `${p.n}${k === '*' ? '' : ' ' + k}` }); }
    }
    if (!changed.length) return [];
    shop.updated = Date.now();
    const put = await fetch(api, {
      method: 'PUT', headers: { ...headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: `${sold ? 'Продано' : 'Знову є'} (${orderId}): ${changed.map((c) => c.label).join(', ')}`.slice(0, 200),
        content: b64enc(JSON.stringify(shop, null, 1) + '\n'), sha: file.sha, branch: 'main',
      }),
    });
    if (put.ok) return changed.map(({ id, s }) => ({ id, s }));
    if (put.status !== 409 && put.status !== 422) throw new Error('gh ' + put.status);
  }
  throw new Error('conflict');
}
async function listOrders(request, env, ctx) {
  if (!await isAdmin(request)) {
    const ip = request.headers.get('CF-Connecting-IP') || '';
    if (tooMany(`auth:${ip}`, 3, 10 * 60 * 1000) && ctx) ctx.waitUntil(alert(env, 'auth', 'Кілька спроб відкрити журнал замовлень з неправильним ключем.', ip));
    return json({ ok: false, error: 'auth' }, 401);
  }
  if (!env.ORDERS) return json({ ok: false, error: 'no_kv' });
  const r = await env.ORDERS.list({ prefix: 'o:', limit: 200 });
  return json({ ok: true, orders: r.keys.filter((k) => k.metadata).map((k) => ({ ...k.metadata, k: k.name })) });
}

/* адмін видаляє замовлення з журналу (і з кабінету покупця); у Telegram з повідомлення знімаються кнопки статусу */
async function deleteOrder(q, request, env) {
  if (!await isAdmin(request)) return json({ ok: false, error: 'auth' }, 401);
  if (!env.ORDERS) return json({ ok: false, error: 'no_kv' });
  const keys = (Array.isArray(q && q.keys) ? q.keys : [q && q.k]).map((k) => String(k || '')).filter((k) => /^o:\d{13}:[\w-]{1,40}$/.test(k)).slice(0, 50);
  if (!keys.length) return json({ ok: false, error: 'bad' }, 400);
  let done = 0;
  for (const k of keys) {
    const o = await env.ORDERS.get(k, 'json');
    await env.ORDERS.delete(k);
    if (!o) continue;
    done++;
    if (o.msg) {
      await env.ORDERS.delete(`m:${o.msg}`);
      if (env.BOT_TOKEN && env.CHAT_ID) await tg(env, 'editMessageReplyMarkup', { chat_id: env.CHAT_ID, message_id: o.msg, reply_markup: { inline_keyboard: [[{ text: '🗑 Видалено з журналу', callback_data: 'noop' }]] } }).catch(() => {});
    }
  }
  return json({ ok: true, deleted: done });
}

/* ---------- адмін: ключ GitHub, який може змінювати репозиторій сайту ---------- */
const adminCache = new Map();
async function isAdmin(request) {
  const token = request.headers.get('X-GH-Token') || '';
  if (token.length < 20) return false;
  const hit = adminCache.get(token);
  if (hit && hit > Date.now()) return true;
  const r = await fetch(`https://api.github.com/repos/${REPO}`, {
    headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json', 'User-Agent': 'mason-orders' },
  });
  if (!r.ok) return false;
  const j = await r.json().catch(() => ({}));
  const ok = !!(j.permissions && j.permissions.push);
  if (ok) adminCache.set(token, Date.now() + 10 * 60 * 1000);
  return ok;
}

/* ---------- нове замовлення ---------- */
async function newOrder(o, request, env, ctx) {
  if (!env.BOT_TOKEN || !env.CHAT_ID) return json({ ok: false, error: 'not_configured' }, 503);
  if (o.hp) return json({ ok: true, id: 'MC-0000' }); // пастка для ботів: людина це поле не бачить
  const test = o.test === true;
  const admin = test && await isAdmin(request);
  const ip = request.headers.get('CF-Connecting-IP') || '';

  if (env.TURNSTILE_SECRET && !admin) {
    const form = new FormData();
    form.append('secret', env.TURNSTILE_SECRET);
    form.append('response', str(o.ts, 2048));
    if (ip) form.append('remoteip', ip);
    const v = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: form }).then((r) => r.json()).catch(() => ({}));
    if (!v.success) {
      if (tooMany(`cap:${ip}`, 3, 10 * 60 * 1000)) ctx.waitUntil(alert(env, 'captcha', 'Кілька замовлень підряд не пройшли перевірку «не бот» — можлива спроба спаму.', ip));
      return json({ ok: false, error: 'captcha' }, 403);
    }
  }
  if (env.ORDERS && ip && !admin) {
    const rk = `r:${ip}`, n = +(await env.ORDERS.get(rk)) || 0;
    if (n >= RATE_MAX) {
      ctx.waitUntil(alert(env, 'rate', `Більше ${RATE_MAX} замовлень за 10 хвилин з однієї адреси — нові відхиляються.`, ip));
      return json({ ok: false, error: 'rate' }, 429);
    }
    await env.ORDERS.put(rk, String(n + 1), { expirationTtl: RATE_WINDOW });
  }

  const name = str(o.name, 80), phone = str(o.phone, 24), tgNick = str(o.tg, 40);
  const city = str(o.city, 120), branch = str(o.branch, 200), comment = String(o.comment ?? '').trim().slice(0, 500);
  const id = /^MC-[A-Z0-9]{4,8}$/.test(o.id) ? o.id : 'MC-' + Math.random().toString(36).slice(2, 7).toUpperCase();
  const items = (Array.isArray(o.items) ? o.items : []).slice(0, MAX_ITEMS).map((x) => ({
    id: str(x && x.id, 40), n: str(x && x.n, 80), b: str(x && x.b, 40), s: str(x && x.s, 12),
    q: Math.max(1, Math.min(99, Math.round(+(x && x.q)) || 1)), p: Math.max(0, Math.round(+(x && x.p)) || 0),
  })).filter((x) => x.n);
  if (!test && (!name || phone.replace(/\D/g, '').length < 10 || !tgNick || !city || !branch || !items.length))
    return json({ ok: false, error: 'missing_fields' }, 400);

  // звіряємо з каталогом сайту: ціна, розмір, наявність
  const shop = await fetch(SHOP_URL, { cf: { cacheTtl: 30 } }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const products = (shop && shop.products) || {};
  let total = 0;
  const lines = items.map((x, i) => {
    const p = x.id && products[x.id];
    const warn = [];
    let price = x.p;
    if (!p) warn.push('немає в каталозі сайту — перевір');
    else {
      price = Math.max(0, Math.round(+p.p) || 0);
      if (price !== x.p) warn.push(`у заявці була ціна ${money(x.p)}`);
      const sizes = Array.isArray(p.s) ? p.s : [], sold = Array.isArray(p.so) ? p.so : [];
      if (sizes.length && x.s && !sizes.includes(x.s)) warn.push(`розміру ${x.s} немає`);
      if (sold.includes(x.s) || (!sizes.length && sold.includes('*'))) warn.push('розмір позначено проданим');
    }
    total += price * x.q;
    const name = p ? str(p.n, 80) : x.n, brand = p ? str(p.b, 40) : x.b;
    return `${i + 1}. ${esc(name)}${brand ? ` (${esc(brand)})` : ''} — розмір ${esc(x.s || '—')} × ${x.q} — ${money(price * x.q)}` +
      (warn.length ? `\n    ⚠️ ${esc(warn.join('; '))}` : '');
  });

  const nick = /^@?[A-Za-z][A-Za-z0-9_]{4,31}$/.test(tgNick) ? tgNick.replace(/^@/, '') : '';
  const before = test ? 0 : await sentBefore(nick, env).catch(() => 0);
  const text = [
    test ? '<b>Тестове замовлення</b> — так виглядатимуть справжні.' : `<b>Нове замовлення ${esc(id)}</b>`,
    '',
    `<b>Ім’я:</b> ${esc(name || '—')}`,
    `<b>Телефон:</b> ${esc(phone || '—')}`,
    `<b>Telegram:</b> ${nick ? '@' + esc(nick) : esc(tgNick || '—')}`,
    `<b>Місто:</b> ${esc(city || '—')}`,
    `<b>Нова Пошта:</b> ${esc(branch || '—')}`,
    ...(comment ? [`<b>Коментар:</b> ${esc(comment)}`] : []),
    '',
    '<b>Товари:</b>',
    ...(lines.length ? lines : ['—']),
    '',
    `<b>Разом:</b> ${money(total)} (за цінами сайту)`,
    ...(before ? [`💳 <b>Картка клієнта −5%:</b> уже ${before} відправлен${before === 1 ? 'ня' : before < 5 ? 'ня' : 'ь'} цьому покупцю — постав знижку: ${money(Math.round(total * 0.95))}`] : []),
    'Передплата 100 ₴, решта при отриманні.',
  ].join('\n').slice(0, 4000);

  const sent = await tg(env, 'sendMessage', {
    chat_id: env.CHAT_ID, text, parse_mode: 'HTML', disable_web_page_preview: true, reply_markup: keyboard('new', nick, '', ''),
  });
  if (!sent.ok) return json({ ok: false, error: 'telegram', detail: sent.description || '' }, 502);

  if (env.ORDERS && !test) {
    const ts = Date.now(), key = orderKey(ts, id);
    const rec = { id, ts, name, phone, tg: nick ? '@' + nick : tgNick, city, branch, comment, items, total, st: 'new', ttn: '', msg: sent.result.message_id };
    const meta = { id, t: ts, n: name.slice(0, 60), tg: rec.tg.slice(0, 40), c: city.slice(0, 60), sum: total, q: items.reduce((a, x) => a + x.q, 0), st: 'new', ttn: '' };
    const save = Promise.all([
      env.ORDERS.put(key, JSON.stringify(rec), { expirationTtl: KEEP, metadata: meta }),
      env.ORDERS.put(`m:${sent.result.message_id}`, key, { expirationTtl: KEEP }),
    ]);
    ctx && ctx.waitUntil ? ctx.waitUntil(save) : await save;
  }
  return json({ ok: true, id });
}

/* ---------- автопост у канал ---------- */
async function channelPost(p, request, env, ctx, ip) {
  if (!env.BOT_TOKEN) return json({ ok: false, error: 'not_configured' }, 503);
  if (!await isAdmin(request)) {
    if (tooMany(`auth:${ip}`, 3, 10 * 60 * 1000)) ctx.waitUntil(alert(env, 'auth', 'Кілька спроб опублікувати в канал з неправильним ключем.', ip));
    return json({ ok: false, error: 'auth' }, 401);
  }
  const chat = env.CHANNEL_ID || '@themasonclub';
  const n = str(p.n, 80), b = str(p.b, 40), price = Math.round(+p.p) || 0, old = Math.round(+p.op) || 0;
  const sizes = (Array.isArray(p.s) ? p.s : []).map((s) => str(s, 12)).filter(Boolean).slice(0, 12);
  const sold = Array.isArray(p.so) ? p.so.map(String) : [];
  const link = /^https:\/\/[^\s"<>]+$/.test(p.link || '') ? p.link : SITE_URL;
  const desc = str(p.d, 400);
  const caption = [
    `<b>${esc(n)}</b>${b ? `\n${esc(b)}` : ''}`,
    '',
    `${old > price ? `<s>${money(old)}</s>  ` : ''}<b>${money(price)}</b>`,
    sizes.length ? `Розміри: ${sizes.map((s) => (sold.includes(s) ? `<s>${esc(s)}</s>` : esc(s))).join(' · ')}` : '',
    (() => { const m = p.m && typeof p.m === 'object' ? p.m : {}; const L = [['l', 'довжина'], ['w', 'ширина'], ['sl', 'рукав'], ['ws', 'талія']].filter(([k]) => +m[k] > 0 && +m[k] < 400); return L.length ? `Заміри: ${L.map(([k, l]) => `${l} ${Math.round(+m[k])}`).join(', ')} см` : ''; })(),
    desc ? `\n${esc(desc)}` : '',
  ].filter((l, i, a) => l !== '' || a[i - 1] !== '').join('\n').slice(0, 1000);
  const markup = { inline_keyboard: [[{ text: 'Замовити на сайті', url: link }]] };

  let res;
  if (p.img && typeof p.img === 'string' && p.img.length < 14_000_000) {
    const bytes = Uint8Array.from(atob(p.img), (c) => c.charCodeAt(0));
    const form = new FormData();
    form.append('chat_id', chat);
    form.append('caption', caption);
    form.append('parse_mode', 'HTML');
    form.append('reply_markup', JSON.stringify(markup));
    form.append('photo', new Blob([bytes], { type: str(p.mime, 40) || 'image/jpeg' }), 'photo.' + (/png/.test(p.mime) ? 'png' : /webp/.test(p.mime) ? 'webp' : 'jpg'));
    res = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendPhoto`, { method: 'POST', body: form }).then((r) => r.json()).catch(() => ({}));
  } else {
    res = await tg(env, 'sendMessage', { chat_id: chat, text: caption, parse_mode: 'HTML', reply_markup: markup });
  }
  if (!res.ok) {
    const d = String(res.description || '');
    return json({ ok: false, error: /chat not found|not enough rights|not a member|administrator/i.test(d) ? 'channel_rights' : 'telegram', detail: d }, 502);
  }
  return json({ ok: true });
}

/* ---------- Нова Пошта: тільки пошук міст і відділень ---------- */
const NP_METHODS = {
  searchSettlements: ['CityName', 'Limit', 'Page'],
  getWarehouses: ['CityRef', 'SettlementRef', 'FindByString', 'Limit', 'Page', 'Language', 'TypeOfWarehouseRef'],
};
/* ---------- кабінет покупця ----------
   Вхід: сайт просить код → покупець відкриває бота за посиланням t.me/<бот>?start=login_<код> і тисне Start →
   бот запам'ятовує його нік → сайт отримує ключ сесії. Замовлення знаходяться за ніком Telegram, вказаним у замовленні. */
const SESSION_TTL = 60 * 24 * 3600;   // вхід тримається 60 днів
const LOGIN_TTL = 15 * 60;            // посилання для входу діє 15 хвилин
const normNick = (s) => String(s || '').trim().toLowerCase().replace(/^https?:\/\/(www\.)?t\.me\//, '').replace(/^@/, '').replace(/[^a-z0-9_]/g, '');
const rnd = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map((b) => b.toString(16).padStart(2, '0')).join('');
let botName = '';
async function getBotName(env) {
  if (botName) return botName;
  const d = await tg(env, 'getMe', {});
  botName = d && d.ok && d.result && d.result.username ? d.result.username : '';
  return botName;
}

async function botStart(msg, env) {
  const m = /^\/start\s+login_([a-f0-9]{24})\b/.exec(String(msg.text || ''));
  const site = { inline_keyboard: [[{ text: '🛍 Відкрити Mason Club', url: SITE_URL }]] };
  if (!m) {
    await tg(env, 'sendMessage', { chat_id: msg.chat.id, text: 'Привіт! Це бот магазину Mason Club. Через нього підтверджується вхід у кабінет на сайті — там видно твої замовлення, статус і номер ТТН.', reply_markup: site });
    return;
  }
  if (!env.ORDERS) return;
  const key = `l:${m[1]}`, cur = await env.ORDERS.get(key);
  if (!cur) {
    await tg(env, 'sendMessage', { chat_id: msg.chat.id, text: 'Посилання для входу вже не діє. Відкрий кабінет на сайті ще раз і натисни «Увійти через Telegram».', reply_markup: site });
    return;
  }
  const nick = normNick(msg.from && msg.from.username);
  if (!nick) {
    await tg(env, 'sendMessage', { chat_id: msg.chat.id, text: 'У твоєму Telegram немає імені користувача (@нік). Замовлення прив\'язуються саме до ніка, тож додай його: Налаштування → Ім\'я користувача. Потім відкрий кабінет на сайті ще раз.', reply_markup: site });
    return;
  }
  const pin = String(100000 + (crypto.getRandomValues(new Uint32Array(1))[0] % 900000));
  await env.ORDERS.put(key, JSON.stringify({ st: 'ok', nick, uid: msg.from.id, pin, tries: 0 }), { expirationTtl: LOGIN_TTL });
  await tg(env, 'sendMessage', { chat_id: msg.chat.id, parse_mode: 'HTML', text: `Код для входу в кабінет: <b>${pin}</b>\n\nВведи його на сайті. Якщо сайт відкритий на цьому ж телефоні — просто повернись туди, вхід підтвердиться сам.\n\nТи входиш як @${nick}.`, reply_markup: site });
}

const ST_TEXT = { new: 'Нове', ok: 'Підтверджено', sent: 'Відправлено', no: 'Скасовано' };
async function account(a, env) {
  if (!env.ORDERS || !env.BOT_TOKEN) return json({ ok: false, error: 'not_configured' }, 503);
  const act = String(a && a.do || '');
  if (act === 'start') {
    const bot = await getBotName(env);
    if (!bot) return json({ ok: false, error: 'bot' }, 503);
    const code = rnd(12);
    await env.ORDERS.put(`l:${code}`, JSON.stringify({ st: 'wait' }), { expirationTtl: LOGIN_TTL });
    return json({ ok: true, code, link: `https://t.me/${bot}?start=login_${code}`, bot });
  }
  if (act === 'poll' || act === 'pin') {
    const code = String(a.code || '');
    if (!/^[a-f0-9]{24}$/.test(code)) return json({ ok: false, error: 'code' }, 400);
    const v = await env.ORDERS.get(`l:${code}`, 'json');
    if (!v) return json({ ok: false, error: 'expired' });
    if (v.st !== 'ok') return json({ ok: false, wait: true });
    if (act === 'pin' && String(a.pin || '') !== v.pin) {
      v.tries = (v.tries || 0) + 1;
      if (v.tries >= 5) { await env.ORDERS.delete(`l:${code}`); return json({ ok: false, error: 'expired' }); }
      await env.ORDERS.put(`l:${code}`, JSON.stringify(v), { expirationTtl: LOGIN_TTL });
      return json({ ok: false, error: 'pin' });
    }
    const token = rnd(32);
    await env.ORDERS.put(`s:${token}`, JSON.stringify({ nick: v.nick, uid: v.uid }), { expirationTtl: SESSION_TTL });
    await env.ORDERS.put(`u:${v.nick}`, String(v.uid), { expirationTtl: 365 * 24 * 3600 }); // нік → акаунт Telegram, щоб адмін бачив його сповіщення про розміри
    await env.ORDERS.delete(`l:${code}`);
    return json({ ok: true, token, nick: v.nick });
  }
  const token = String(a.token || '');
  if (!/^[a-f0-9]{64}$/.test(token)) return json({ ok: false, error: 'auth' }, 401);
  if (act === 'logout') { await env.ORDERS.delete(`s:${token}`); return json({ ok: true }); }
  const s = await env.ORDERS.get(`s:${token}`, 'json');
  if (!s || !s.nick) return json({ ok: false, error: 'auth' }, 401);
  if (act === 'watch' || act === 'unwatch') {
    if (s.view) return json({ ok: false, error: 'view' }, 403); // адмін дивиться кабінет — змінювати нічого не можна
    return await watchSize(act, a, s, env);
  }
  if (act !== 'orders') return json({ ok: false, error: 'do' }, 400);
  // свої замовлення: за ніком Telegram з метаданих журналу (до 1000 останніх записів)
  const mine = [];
  let cursor;
  for (let page = 0; page < 5; page++) {
    const r = await env.ORDERS.list({ prefix: 'o:', limit: 200, cursor });
    for (const k of r.keys) if (k.metadata && normNick(k.metadata.tg) === s.nick) mine.push(k.name);
    if (r.list_complete || !r.cursor) break;
    cursor = r.cursor;
  }
  const recs = (await Promise.all(mine.slice(0, 30).map((k) => env.ORDERS.get(k, 'json')))).filter(Boolean).sort((x, y) => y.ts - x.ts);
  const out = await Promise.all(recs.map(async (o) => ({
    id: o.id, ts: o.ts, st: o.st || 'new', stText: ST_TEXT[o.st] || 'Нове', ttn: o.ttn || '', total: o.total,
    city: o.city, branch: o.branch,
    items: (o.items || []).map((x) => ({ id: x.id, n: x.n, b: x.b, s: x.s, q: x.q, p: x.p })),
    track: o.ttn ? await npTrack(o.ttn, o.phone, env) : null,
  })));
  const watches = s.uid ? (await env.ORDERS.get(`wu:${s.uid}`, 'json')) || [] : [];
  const noCard = !!(await env.ORDERS.get(`nc:${s.nick}`));
  const card = !noCard && recs.some((o) => o.st === 'sent');
  return json({ ok: true, nick: s.nick, orders: out, watches, card, noCard, view: !!s.view });
}

/* адмін: відкрити кабінет покупця за ніком (тільки перегляд, 1 година) і сховати картку клієнта конкретному покупцю */
const VIEW_TTL = 3600;
async function adminAccount(q, request, env, ctx, ip) {
  if (!await isAdmin(request)) {
    if (tooMany(`auth:${ip}`, 3, 10 * 60 * 1000) && ctx) ctx.waitUntil(alert(env, 'auth', 'Кілька спроб відкрити кабінет покупця з неправильним ключем.', ip));
    return json({ ok: false, error: 'auth' }, 401);
  }
  if (!env.ORDERS) return json({ ok: false, error: 'no_kv' });
  const nick = normNick(q && q.nick);
  if (!/^[a-z0-9_]{3,32}$/.test(nick)) return json({ ok: false, error: 'nick' }, 400);
  if (q.do === 'card') {
    if (q.hide) await env.ORDERS.put(`nc:${nick}`, '1'); else await env.ORDERS.delete(`nc:${nick}`);
    return json({ ok: true, nick, noCard: !!q.hide });
  }
  if (q.do !== 'view') return json({ ok: false, error: 'do' }, 400);
  const uid = Number(await env.ORDERS.get(`u:${nick}`)) || 0;
  const token = rnd(32);
  await env.ORDERS.put(`s:${token}`, JSON.stringify({ nick, uid, view: true }), { expirationTtl: VIEW_TTL });
  return json({ ok: true, token, nick, exp: Date.now() + VIEW_TTL * 1000 });
}

/* «повідомити, коли з'явиться»: список на товар (w:<id>) і на покупця (wu:<uid>) */
const WATCH_TTL = 180 * 24 * 3600;
async function watchSize(act, a, s, env) {
  const id = str(a.id, 40), size = str(a.s, 12) || '*', name = str(a.n, 80);
  if (!/^[\w-]{1,40}$/.test(id)) return json({ ok: false, error: 'id' }, 400);
  let mine = (await env.ORDERS.get(`wu:${s.uid}`, 'json')) || [];
  let list = (await env.ORDERS.get(`w:${id}`, 'json')) || [];
  mine = mine.filter((x) => !(x.id === id && x.s === size));
  list = list.filter((x) => !(x.u === s.uid && x.s === size));
  if (act === 'watch') {
    if (mine.length >= 30) return json({ ok: false, error: 'too_many' });
    mine.unshift({ id, s: size, n: name, t: Date.now() });
    list.push({ u: s.uid, s: size });
  }
  await env.ORDERS.put(`wu:${s.uid}`, JSON.stringify(mine.slice(0, 30)), { expirationTtl: WATCH_TTL });
  if (list.length) await env.ORDERS.put(`w:${id}`, JSON.stringify(list.slice(-500)), { expirationTtl: WATCH_TTL });
  else await env.ORDERS.delete(`w:${id}`);
  return json({ ok: true, watches: mine });
}

/* адмінка повернула розміри в наявність → написати тим, хто чекав */
async function notifyBack(q, request, env) {
  if (!await isAdmin(request)) return json({ ok: false, error: 'auth' }, 401);
  if (!env.ORDERS || !env.BOT_TOKEN) return json({ ok: false, error: 'not_configured' }, 503);
  const id = str(q && q.id, 40), name = str(q && q.n, 80);
  const sizes = (Array.isArray(q && q.sizes) ? q.sizes : []).map((x) => str(x, 12)).filter(Boolean);
  if (!/^[\w-]{1,40}$/.test(id) || !sizes.length) return json({ ok: false, error: 'bad' }, 400);
  const list = (await env.ORDERS.get(`w:${id}`, 'json')) || [];
  const hit = list.filter((x) => x.s === '*' || sizes.includes(x.s)), keep = list.filter((x) => !hit.includes(x));
  let sent = 0;
  for (const x of hit) {
    const r = await tg(env, 'sendMessage', {
      chat_id: x.u, parse_mode: 'HTML',
      text: `🔔 <b>${esc(name || 'Річ')}</b>${x.s && x.s !== '*' ? ` — розмір <b>${esc(x.s)}</b>` : ''} знову в наявності в Mason Club. Встигни забрати!`,
      reply_markup: { inline_keyboard: [[{ text: 'Відкрити на сайті', url: `${SITE_URL}#p-${id}` }]] },
    });
    if (r && r.ok) sent++;
    const mine = ((await env.ORDERS.get(`wu:${x.u}`, 'json')) || []).filter((w) => !(w.id === id && w.s === x.s));
    await env.ORDERS.put(`wu:${x.u}`, JSON.stringify(mine), { expirationTtl: WATCH_TTL });
  }
  if (keep.length) await env.ORDERS.put(`w:${id}`, JSON.stringify(keep), { expirationTtl: WATCH_TTL });
  else await env.ORDERS.delete(`w:${id}`);
  return json({ ok: true, sent });
}

/* повторний покупець: уже є відправлені замовлення на цей нік → картка клієнта −5% */
async function sentBefore(nick, env) {
  if (!env.ORDERS || !nick) return 0;
  const n = normNick(nick);
  let cnt = 0, cursor;
  for (let page = 0; page < 5; page++) {
    const r = await env.ORDERS.list({ prefix: 'o:', limit: 200, cursor });
    for (const k of r.keys) if (k.metadata && k.metadata.st === 'sent' && normNick(k.metadata.tg) === n) cnt++;
    if (r.list_complete || !r.cursor) break;
    cursor = r.cursor;
  }
  return cnt;
}

/* статус посилки з Нової Пошти (кеш 10 хвилин) */
async function npTrack(ttn, phone, env) {
  try {
    const cache = typeof caches !== 'undefined' ? caches.default : null;
    const key = new Request('https://np-track.mason/' + ttn);
    if (cache) { const hit = await cache.match(key); if (hit) return await hit.json(); }
    const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 4000);
    const r = await fetch('https://api.novaposhta.ua/v2.0/json/', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ac.signal,
      body: JSON.stringify({ apiKey: env.NP_KEY || '', modelName: 'TrackingDocument', calledMethod: 'getStatusDocuments',
        methodProperties: { Documents: [{ DocumentNumber: ttn, Phone: String(phone || '').replace(/\D/g, '').slice(-12) }] } }),
    });
    clearTimeout(tm);
    const d = await r.json().catch(() => ({}));
    const x = d && d.success && Array.isArray(d.data) && d.data[0];
    const res = x ? { status: str(x.Status, 120), code: str(x.StatusCode, 6), date: str(x.ScheduledDeliveryDate || x.ActualDeliveryDate, 30), wh: str(x.WarehouseRecipient, 120) } : null;
    if (cache && res) await cache.put(key, new Response(JSON.stringify(res), { headers: { 'Cache-Control': 'max-age=600' } }));
    return res;
  } catch (_) { return null; }
}

async function novaPoshta(q, env) {
  const keys = NP_METHODS[q && q.method];
  if (!keys) return json({ success: false, error: 'method' }, 400);
  const props = {};
  for (const k of keys) if (q.props && q.props[k] != null) props[k] = String(q.props[k]).slice(0, 100);
  // однакові запити беремо з кешу Cloudflare: менше навантаження і швидше
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const key = new Request('https://np-cache.mason/' + q.method + '?q=' + encodeURIComponent(JSON.stringify(props)));
  if (cache) { const hit = await cache.match(key); if (hit) return json(await hit.json()); }
  const r = await fetch('https://api.novaposhta.ua/v2.0/json/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ apiKey: env.NP_KEY || '', modelName: 'Address', calledMethod: q.method, methodProperties: props }),
  });
  const d = await r.json().catch(() => ({}));
  const out = { success: !!d.success, data: Array.isArray(d.data) ? d.data : [] };
  if (cache && out.success) await cache.put(key, new Response(JSON.stringify(out), { headers: { 'Content-Type': 'application/json', 'Cache-Control': `max-age=${q.method === 'searchSettlements' ? 86400 : 3600}` } })).catch(() => {});
  return json(out);
}

/* ---------- сторінка налаштування ---------- */
const page = (body) =>
  new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mason Club — замовлення</title><body style="font:16px/1.55 system-ui;max-width:600px;margin:40px auto;padding:0 16px">${body}</body>`,
    { headers: { ...CORS, 'Content-Type': 'text/html; charset=utf-8' } });

async function connectButtons(url, env) {
  if (!env.BOT_TOKEN || !env.CHAT_ID) return page('<h2>Спершу додай BOT_TOKEN і CHAT_ID</h2>');
  // відкрити цю адресу може будь-хто, тому вона нічого не ламає: перепідключає кнопки тільки якщо вони не працюють
  const info = await tg(env, 'getWebhookInfo', {});
  const cur = (info.ok && info.result) || {};
  const broken = /40[13]|forbidden|unauthorized|wrong response/i.test(cur.last_error_message || '') && (Date.now() / 1000 - (cur.last_error_date || 0)) < 7 * 24 * 3600;
  if (cur.url === `${url.origin}/tg` && !broken)
    return page('<h2>Кнопки вже підключені ✓</h2><p>Нічого робити не треба.</p><p><a href="./">← Назад</a></p>');
  const r = await tg(env, 'setWebhook', {
    url: `${url.origin}/tg`, secret_token: await hookSecret(env), allowed_updates: ['message', 'callback_query'], drop_pending_updates: false,
  });
  return page(r.ok
    ? '<h2>Кнопки підключено ✓</h2><p>Тепер під кожним замовленням у Telegram будуть кнопки «Підтвердити», «Скасувати», «Відправлено». Щоб додати ТТН, дай відповідь на повідомлення із замовленням номером накладної.</p><p><a href="./">← Назад</a></p>'
    : `<h2>Не вийшло підключити кнопки</h2><p>Telegram відповів: ${esc(r.description || '')}</p>
<p>Нічого страшного — кнопки працюватимуть і без цього, з затримкою до хвилини. У Cloudflare відкрий цей обробник → <b>Settings → Triggers → Cron Triggers → Add</b> → обери «кожну хвилину» (<code>* * * * *</code>) → <b>Add / Deploy</b>.</p>
<p>Можна також спробувати підключити напряму пізніше: Telegram іноді не бачить нові адреси перші години. <a href="./">← Назад</a></p>`);
}

async function setupPage(url, env) {
  if (!env.BOT_TOKEN) return page('<h2>Майже готово</h2><p>Додай секрет <b>BOT_TOKEN</b> (ключ бота від @BotFather) у Settings → Variables and Secrets і онови цю сторінку.</p>');
  if (!env.CHAT_ID) {
    const d = await tg(env, 'getUpdates', {});
    if (!d.ok) return page('<h2>Не вдалося прочитати бота</h2><p>Перевір <b>BOT_TOKEN</b>: скопіюй його з @BotFather ще раз.</p>');
    const seen = new Map();
    for (const u of d.result || []) {
      const c = (u.message || u.edited_message || u.channel_post || {}).chat;
      if (c) seen.set(c.id, c.username ? '@' + c.username : c.title || c.first_name || '');
    }
    if (!seen.size) return page('<h2>Ще один крок</h2><p>З акаунта менеджера відкрий свого бота в Telegram, натисни <b>Start</b> (або напиши будь-що) і онови цю сторінку.</p>');
    return page('<h2>Знайшов, хто писав боту</h2><p>Скопіюй число навпроти акаунта менеджера і додай його як змінну <b>CHAT_ID</b>:</p><ul>' +
      [...seen].map(([id, who]) => `<li><b>${esc(who)}</b> — <code style="font-size:18px">${id}</code></li>`).join('') + '</ul>');
  }
  const hook = await tg(env, 'getWebhookInfo', {});
  const hooked = hook.ok && hook.result && hook.result.url === `${url.origin}/tg`;
  const row = (ok, text) => `<li>${ok ? '✅' : '⬜️'} ${text}</li>`;
  return page(`<h2>Обробник замовлень працює ✓</h2>
<p>Встав адресу цієї сторінки в адмінці сайту: вкладка «Замовлення».</p>
<ul style="padding-left:20px">
${row(true, 'Замовлення надходять у Telegram')}
${row(hooked, hooked ? 'Кнопки статусу підключені напряму' : 'Кнопки статусу: <a href="?hook=1"><b>підключити напряму</b></a> або через Cron Trigger щохвилини (Settings → Triggers)')}
${row(!!env.TURNSTILE_SECRET, 'Захист від спаму (TURNSTILE_SECRET)')}
${row(!!env.ORDERS, 'Журнал замовлень для адмінки (KV-сховище ORDERS)')}
${row(!!(env.GH_TOKEN && env.ORDERS), 'Автоматична наявність: «Підтвердити» позначає розміри проданими (GH_TOKEN + журнал)')}
${row(true, 'Запити приймаються тільки з сайту магазину, ліміти й сповіщення про підозрілу активність увімкнені')}
${row(true, `Автопост у канал ${esc(env.CHANNEL_ID || '@themasonclub')} — бот має бути адміністратором каналу`)}
</ul>`);
}
