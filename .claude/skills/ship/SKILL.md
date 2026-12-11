---
name: ship
description: Зібрати сайт Mason Club, прогнати всі тести, закомітити, запушити й дочекатися публікації на GitHub Pages. Запускає тільки власник командою /ship.
disable-model-invocation: true
---

# /ship — опублікувати зміни

Аргумент (необов'язковий) — опис змін для коміту українською. Без нього склади опис сам із `git diff`.

1. **Підтягнути свіже.** `git stash -u` (якщо є незакомічене) → `git pull --rebase origin main` → `git stash pop`. Конфлікт — зупинись і покажи власнику, які файли.
2. **Тести.** `bash tests/run.sh`. Хоч один ✗ — **не публікуй**: покажи, що впало, виправ або спитай. Не вимикай і не послаблюй тест, щоб він пройшов.
3. **Що йде в коміт.** `git status --short` і `git diff --stat`. Переконайся, що серед змін немає ключів, `.env`, `index_single.html` і випадкових файлів.
4. **Коміт.** `git add -A && git commit -m "<опис українською: що змінилось для покупця або адміна>"`.
5. **Push.** `git push origin main`.
6. **Дочекатися сайту.** `gh run watch $(gh run list -L 1 --json databaseId -q '.[0].databaseId') --exit-status`. Якщо впало — `gh run view --log-failed`, покажи причину.
7. **Worker.** Якщо в цьому push змінився `worker/orders.js` (`git diff --name-only HEAD~1 -- worker/`), прямо скажи власнику:
   > Онови worker у Cloudflare: відкрий worker/orders.js на GitHub → Copy raw file → Cloudflare → Workers & Pages → mason-orders → Edit code → виділи все, встав → Deploy.
8. **Підсумок.** 2–3 рядки: що опубліковано, що перевірили тести, чи треба оновити worker. Посилання: https://elgraccie.github.io (оновлюється до хвилини).
