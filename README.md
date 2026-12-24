# pozharnye-vyezdy

Сайт-подсказка по расписанию выезда Новокузнецкого пожарно-спасательного гарнизона: пользователь вводит улицу (с подсказками из справочника), при необходимости номер дома — сайт показывает пожарную часть (машину) и район выезда.

**Сайт (демо):** https://winerbk.github.io/pozharnye-vyezdy/ — GitHub Pages, ветка `main`, каталог `/docs`.

## Что внутри

```
pozharnye-vyezdy/
├── PLAN.md                 план этапов (RU)
├── DECISIONS.md            журнал принятых решений
├── AGENTS.md               правила работы для агента в этом проекте
├── README.md               этот файл
├── .env.example            пример переменных окружения (секреты — в .env, не в git)
├── .gitignore
├── data/
│   ├── reference/          исходники: тексты документов (.txt)
│   │   ├── schedule_raw.txt Расписание выезда (извлечено из .doc, с маркерами ячеек)
│   │   └── boundaries.txt  Приложение №4 — границы районов (извлечено из .doc)
│   └── (позже) streets.json, districts.json, dispatch.json — справочники для сайта
└── docs/                   статика для GitHub Pages: index.html, style.css, search.js, app.js, data/
```

## Как это работает (замысел)

- Сайт статичный: одна страница, никакого сервера и БД.
- Данные лежат рядом с сайтом файлами — ответ мгновенный, работает офлайн с телефона.
- Обновление списка = замена файла данных.
- Хостинг: GitHub Pages, `https://winerbk.github.io/pozharnye-vyezdy/` (source: main /docs).
- Обновление: `python3 scripts/sync_site_data.py` → commit → push → Pages пересобирается за 1–2 мин; проверка: `python3 scripts/check_pages.py`.

## Данные

- `data/reference/schedule_raw.txt` — Расписание выезда (УСТАРЕВШЕЕ, ждём актуальное от клиента): по каждой части район выезда и колонки по рангам пожара (АСР, №1, №1-бис … №5): привлекаемые подразделения + расчётное время прибытия.
- `data/reference/boundaries.txt` — Приложение №4: описание территориальных границ районов и подрайонов выезда.

Справочника улиц по районам в документах нет — его нужно собрать отдельно (см. `PLAN.md`, этап 1).

## Правила

- Чужие секреты — только в `.env` / `.github_token` (в `.gitignore`), в чат и в git не попадают.
- Имена файлов — латиницей.
- Решения — в `DECISIONS.md`.

## Пересборка данных (правило E)

- `python3 scripts/rebuild_all.py` — скачать сырьё из OSM (`data/raw/`, в git не хранится) и пересобрать все справочники: `streets.json`, `kuybyshevsky_psc.json`, `dispatch.json`, `house_rules.json`, затем валидация и копия в `docs/data/`.
- `python3 scripts/rebuild_all.py --no-fetch` — то же, но из уже скачанного `data/raw/`.
- Схемы файлов данных: `data/schema/*.schema.json`; валидатор: `python3 scripts/validate_data.py` (запускается в `rebuild_all.py` и в pytest).
- В каждом файле данных есть `version` и `date`.
- Тесты: `uv run --with pytest pytest -q` и `node --test tests/search.test.mjs`.
