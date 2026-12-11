// Швидка перевірка без браузера: worker імпортується, кожен <script> сайту без синтаксичних помилок,
// у зібраному index.html не лишилось заглушок __ЩОСЬ__.
// Запуск: node tests/check_syntax.mjs [файл.html ...]   (без аргументів — src/template.html і index.html)
import { readFileSync, existsSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
let bad = 0;
const say = (ok, what) => { console.log((ok ? '  ✓ ' : '  ✗ ') + what); if (!ok) bad++; };

const files = process.argv.slice(2).filter((f) => f.endsWith('.html'));
const checkWorker = process.argv.length <= 2 || process.argv.slice(2).some((f) => f.endsWith('.js'));
if (checkWorker) {
  try { const w = await import(pathToFileURL(join(ROOT, 'worker/orders.js')) + '?' + Date.now()); say(typeof w.default?.fetch === 'function', 'worker/orders.js: синтаксис ок, є fetch'); }
  catch (e) { say(false, 'worker/orders.js: ' + e.message); }
}
for (const f of files.length ? files : ['src/template.html', 'index.html']) {
  const p = f.startsWith('/') ? f : join(ROOT, f);
  if (!existsSync(p)) continue;
  const html = readFileSync(p, 'utf8');
  const scripts = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]).filter((s) => s.trim() && !/^\s*[{\[]\s*"/.test(s));
  let n = 0;
  for (const [i, s] of scripts.entries()) { try { new Function(s); n++; } catch (e) { say(false, `${f}: скрипт №${i + 1} — ${e.message}`); } }
  say(n === scripts.length, `${f}: ${n} з ${scripts.length} скриптів без помилок`);
  if (f.endsWith('index.html')) { const left = html.match(/__[A-Z0-9]{2,}__/g); say(!left, 'index.html: немає незамінених заглушок' + (left ? ' ' + [...new Set(left)].join(', ') : '')); }
}
process.exit(bad ? 1 : 0);
