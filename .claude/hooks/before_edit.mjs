// Перед правкою: не дати редагувати згенерований index.html і не дати записати ключі в репозиторій.
import { readFileSync } from 'node:fs';
const input = JSON.parse(readFileSync(0, 'utf8') || '{}');
const t = input.tool_input || {};
const f = String(t.file_path || '').replace(/\\/g, '/');
const block = (why) => { process.stderr.write(why); process.exit(2); };
if (/(^|\/)index(_single)?\.html$/.test(f) && !/\/tests\//.test(f))
  block('index.html збирається з src/template.html командою `python3 src/build.py` — правка тут зітреться при наступній збірці. Редагуй src/template.html.');
const text = [t.content, t.new_string, ...(t.edits || []).map((e) => e.new_string)].filter(Boolean).join('\n');
const secret = /\bghp_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}\b|\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b|\bsk-[A-Za-z0-9]{32,}\b/.exec(text);
if (secret) block('Схоже на ключ або токен (' + secret[0].slice(0, 8) + '…). Ключі живуть тільки в Cloudflare (Settings → Variables and Secrets), не в репозиторії.');
