#!/usr/bin/env bash
# Усі перевірки сайту й обробника замовлень. Запуск з кореня репозиторію:
#   bash tests/run.sh          — усе (збирає index.html, ~2–3 хв)
#   bash tests/run.sh quick    — тільки синтаксис і worker (кілька секунд, без браузера)
set -u
cd "$(dirname "$0")/.."
PY=$(command -v python3 || command -v python)
fail=0
step(){ echo; echo "════ $1"; shift; "$@" || fail=1; }
step "Збірка index.html" "$PY" src/build.py
step "Синтаксис" node tests/check_syntax.mjs
step "Worker: кабінети, картка, ТТН" node tests/worker.test.mjs
if [ "${1:-}" != quick ]; then
  step "Сторінки: шапка, контраст, помилки JS" "$PY" tests/test_pages.py
  step "Кабінет покупця з адмінки" "$PY" tests/test_account.py
  step "Усі кнопки: телефон і комп'ютер" "$PY" tests/test_clicks.py
  step "Вікна й меню не налазять одне на одне" "$PY" tests/test_layers.py
fi
echo
if [ $fail = 0 ]; then echo "✅ Усі перевірки пройшли"; else echo "❌ Є помилки — дивись ✗ вище"; fi
exit $fail
