# Календар маркетингу CORE

Інтерактивний календар маркетингу BE@RBRICK AUDIO Core на 2027: дропи, Medicom, SMM, SEO/AI, локалізація, CRO, email, PR, бюджет реклами.

Сторінка: https://nastyaderkach-dev.github.io/bearbrick-core-calendar./

**Якщо чат з Claude пропав — див. [RESTORE.md](RESTORE.md): що де лежить, як продовжити в новому чаті, ключові рішення.**

## Як перебудувати календар

Сторінка (`index.html`) читає `data.json`. Частину задач вона дораховує сама в браузері: місячний цикл Core, темп SMM, задачі бюджету.

| Файл | Що робить |
|---|---|
| `src/gen.py` | Генерує `data.json`: дропи і шаблон Critical Path, погодження Medicom, зустрічі, SEO/AI, локалізація, CRO, email, PR, адвент |
| `src/gen_ics.py` | Генерує підписки на календар (`ics/`) з повного експорту даних |
| `src/tools/export_full_data.py` | Відкриває сторінку в Playwright і зберігає повні дані разом із задачами, які дораховує браузер |
| `src/tools/audit.py` | Перевірки: навантаження, порядок кроків, код-фризи, вихідні, частота листів |
| `src/tools/ui_test.py` | Проходить усі вкладки і кнопки, шукає помилки |
| `src/v2/` | Чернетка v2 за аудитом PM: сторінка лежить у `v2/` |

Кроки:

```bash
python3 src/gen.py data.json                 # 1. дані
python3 -m http.server 8765 &                # 2. локальний сервер з кореня репозиторію
#   в export_full_data.py тимчасово додати в index.html після buildCycle();buildSMM();buildBudget(); рядок window.__D=()=>D;
python3 src/tools/export_full_data.py        # 3. повні дані → /tmp/full_data.json (потім прибрати window.__D)
python3 src/gen_ics.py /tmp/full_data.json ics   # 4. підписки
python3 src/tools/audit.py                   # 5. перевірки
```

Скрипти в `src/tools/` мають шляхи `/tmp/...` і порт `8765`: за потреби змініть їх на свої.
