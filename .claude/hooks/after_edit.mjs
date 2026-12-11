// Після кожної правки worker або шаблону сайту — швидка перевірка синтаксису.
// Якщо зламано, Claude одразу бачить помилку (exit 2 → текст іде назад у розмову).
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
const input = JSON.parse(readFileSync(0, 'utf8') || '{}');
const f = String(input.tool_input?.file_path || '').replace(/\\/g, '/');
const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();
let arg = '';
if (/\/worker\/[^/]+\.js$/.test(f)) arg = 'worker/orders.js';
else if (/\/src\/template\.html$/.test(f)) arg = 'src/template.html';
if (!arg) process.exit(0);
try {
  execFileSync('node', ['tests/check_syntax.mjs', arg], { cwd: root, stdio: 'pipe' });
} catch (e) {
  process.stderr.write(`Після правки ${arg} знайдено помилку:\n${e.stdout || ''}${e.stderr || ''}\nВиправ, перш ніж іти далі.`);
  process.exit(2);
}
