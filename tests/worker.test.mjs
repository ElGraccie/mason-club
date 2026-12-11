// Тести worker/orders.js без Cloudflare і без Telegram: пам'ять замість KV, підроблені GitHub і Telegram.
// Запуск: node tests/worker.test.mjs
import W from '../worker/orders.js';
let bad = 0;
const check = (ok, what) => { console.log((ok ? '  ✓ ' : '  ✗ ') + what); if (!ok) bad++; };

function makeKV() {
  const m = new Map();
  return {
    m,
    async get(k, t) { const v = m.get(k); return v ? (t === 'json' ? JSON.parse(v.v) : v.v) : null; },
    async put(k, v, o = {}) { m.set(k, { v, m: o.metadata }); },
    async delete(k) { m.delete(k); },
    async getWithMetadata(k) { const v = m.get(k); return { value: v ? v.v : null, metadata: v ? v.m : null }; },
    async list({ prefix }) { return { keys: [...m.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name, metadata: m.get(name).m })), list_complete: true }; },
  };
}
let tgSent = [];
globalThis.fetch = async (u, o = {}) => {
  u = String(u);
  if (u.includes('api.github.com/repos')) { const ok = String(o.headers?.Authorization || '').includes('good'); return new Response(JSON.stringify({ permissions: { push: ok } }), { status: ok ? 200 : 401 }); }
  if (u.includes('api.telegram.org')) { const b = JSON.parse(o.body || '{}'); tgSent.push({ method: u.split('/').pop(), ...b }); }
  return new Response('{"ok":true,"result":{"message_id":1}}');
};
const ctx = { waitUntil() {} };
const SITE = 'https://elgraccie.github.io';
const GOOD = 'ghp_good' + 'x'.repeat(30), BAD = 'ghp_bad_' + 'x'.repeat(30);

/* ---------- адмін: перегляд кабінету і картка ---------- */
console.log('\n— кабінет покупця з адмінки');
{
  const KV = makeKV(); const env = { ORDERS: KV, BOT_TOKEN: 't', CHAT_ID: '-100' };
  await KV.put('o:1:MC-1', JSON.stringify({ id: 'MC-1', ts: 1, st: 'sent', ttn: '', total: 100, items: [] }), { metadata: { tg: '@Buyer_One', st: 'sent' } });
  await KV.put('wu:777', JSON.stringify([{ id: 'p1', s: 'M', n: 'Худі' }]));
  await KV.put('u:buyer_one', '777');
  const call = async (body, key) => { const r = await W.fetch(new Request('https://w.dev/', { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: SITE, ...(key ? { 'X-GH-Token': key } : {}) }, body: JSON.stringify(body) }), env, ctx); return [r.status, await r.json()]; };

  check((await call({ asacc: { do: 'view', nick: 'buyer_one' } }, BAD))[0] === 401, 'неправильний ключ адмінки → 401');
  check((await call({ asacc: { do: 'view', nick: 'buyer_one' } }))[0] === 401, 'без ключа → 401');
  check((await call({ asacc: { do: 'view', nick: '@a' } }, GOOD))[0] === 400, 'закороткий нік → 400');
  const [, v] = await call({ asacc: { do: 'view', nick: 'https://t.me/Buyer_One' } }, GOOD);
  check(v.ok && v.nick === 'buyer_one' && v.token?.length >= 32, 'нік з посиланням t.me приймається, видається вхід');
  check(Math.abs(v.exp - Date.now() - 3600e3) < 5000, 'вхід діє 1 годину');
  let [, o] = await call({ acc: { do: 'orders', token: v.token } });
  check(o.view === true && o.orders.length === 1 && o.card === true, 'адмін бачить замовлення й картку покупця');
  check(o.watches.length === 1, 'адмін бачить розміри, на які чекає покупець');
  check((await call({ acc: { do: 'watch', token: v.token, id: 'p2', s: 'L' } }))[0] === 403, 'у перегляді не можна змінити сповіщення');
  check((await call({ asacc: { do: 'card', nick: 'buyer_one', hide: true } }))[0] === 401, 'сховати картку без ключа не можна');
  await call({ asacc: { do: 'card', nick: 'buyer_one', hide: true } }, GOOD);
  [, o] = await call({ acc: { do: 'orders', token: v.token } });
  check(o.card === false && o.noCard === true, 'картку сховано цьому покупцю');
  await call({ asacc: { do: 'card', nick: 'buyer_one', hide: false } }, GOOD);
  [, o] = await call({ acc: { do: 'orders', token: v.token } });
  check(o.card === true && o.noCard === false, 'картку знову видно');
  await call({ acc: { do: 'logout', token: v.token } });
  check((await call({ acc: { do: 'orders', token: v.token } }))[0] === 401, 'після виходу вхід більше не діє');
}

/* ---------- ТТН з Telegram ---------- */
console.log('\n— ТТН у боті');
{
  const KV = makeKV(); const env = { ORDERS: KV, BOT_TOKEN: 't', CHAT_ID: '-100' };
  const rec = { id: 'MC-7K2QF', ts: 1, st: 'ok', ttn: '', tg: '@Buyer_One', items: [], msg: 500 };
  const reset = async () => { await KV.put('o:1:MC-7K2QF', JSON.stringify(rec), { metadata: { tg: '@Buyer_One', st: 'ok' } }); await KV.put('m:500', 'o:1:MC-7K2QF'); };
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('mason:t'));
  const SECRET = [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 48);
  const send = async (text, { chat = -100, type = 'group', reply = null } = {}) => {
    tgSent = [];
    const message = { message_id: 900, chat: { id: chat, type }, text, from: { id: 1 }, ...(reply ? { reply_to_message: { message_id: reply, from: { is_bot: true }, reply_markup: { inline_keyboard: [] } } } : {}) };
    await W.fetch(new Request('https://w.dev/tg', { method: 'POST', headers: { 'X-Telegram-Bot-Api-Secret-Token': SECRET }, body: JSON.stringify({ message }) }), env, ctx);
    const said = tgSent.filter((x) => x.method === 'sendMessage').map((x) => x.text).join(' | ');
    return { said, rec: JSON.parse(KV.m.get('o:1:MC-7K2QF').v) };
  };
  await reset();
  check(/Не знаю, до якого замовлення/.test((await send('20451234567890')).said), '14 цифр без відповіді й номера замовлення → бот питає, до якого замовлення');
  check(/13 цифр/.test((await send('2045 1234 5678 9', { reply: 500 })).said), '13 цифр → бот каже, що має бути 14');
  check((await send('+380 67 123 45 67', { reply: 500 })).said === '', 'телефон у відповіді бот ігнорує');
  check((await send('клієнт просить завтра', { reply: 500 })).said === '', 'звичайну переписку бот ігнорує');
  check(/не бачу ТТН/.test((await send('MC-7K2QF')).said), 'номер замовлення без ТТН → підказка формату');
  check(/тільки в чаті/.test((await send('20451234567890', { chat: 42, type: 'private' })).said), 'ТТН у чужому чаті → підказка, куди писати');
  let r = await send('mc-7k2qf 2045 1234 5678 90');
  check(r.rec.st === 'sent' && r.rec.ttn === '20451234567890' && /прив'язано/.test(r.said), '«MC-XXXXX ТТН» без відповіді → прив’язано, статус «Відправлено»');
  await reset();
  r = await send('20451234567899', { reply: 500 });
  check(r.rec.ttn === '20451234567899' && /прив'язано/.test(r.said), 'відповідь на замовлення з 14 цифрами → прив’язано');
  check(/Не знайшов замовлення MC-ZZZZZ/.test((await send('MC-ZZZZZ 20451234567890')).said), 'невідоме замовлення → так і каже');
  check(/немає в журналі/.test((await send('20451234567890', { reply: 777 })).said), 'замовлення лише в Telegram → попереджає, що на сайті не з’явиться');
}

console.log(bad ? `\n${bad} перевірок не пройшло` : '\nусе гаразд');
process.exit(bad ? 1 : 0);
