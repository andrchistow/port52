# КИТ — учебная гавань

Форум Port 52 + учебный раздел КИТ.

## Быстрый старт

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt

export P52_AUTH_MODE=bearer
export P52_ALLOWED_ORIGINS=http://127.0.0.1:8010
uvicorn main:app --reload --port 8001
```

API: `http://127.0.0.1:8001`, docs: `/docs`.

Статика (эмуляция GitHub Pages):

```bash
cd backend/frontend
python3 -m http.server 8010
```

Открыть `http://127.0.0.1:8010/learning/`.

## Демо на хакатоне

Сценарий на 2–3 минуты, демо-аккаунт и что делать при сбое — в [`DEMO.md`](DEMO.md).

## Тесты

```bash
cd backend
.venv/bin/pytest -q
```

## Сборка GitHub Pages

`docs/` — деплой-артефакт. Не править руками; собирать из `backend/frontend`:

```bash
P52_PUBLIC_API_ORIGIN=https://<wispbyte-app> python3 scripts/build_pages.py
```

## Конфигурация

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `DATABASE_PATH` | `backend/posts.sqlite3` | SQLite |
| `P52_AUTH_MODE` | `bearer` | `bearer` (хакатон) или `cookie` (после VPS) |
| `P52_ALLOWED_ORIGINS` | localhost | CORS allowlist |
| `P52_SESSION_TTL_HOURS` | `12` | Срок жизни Bearer-токена |
| `P52_DEV_AUTH` | `0` | Только localhost; не включать в prod |

## Статус

- Этап 1: авторизация, каталог, карта, запись на курс — готово.
- Этап 2: уроки, блоки и упражнения — базово готово:
  - 34 узла курса (27 уроков, 6 чекпоинтов, проект);
  - 150 блоков теории и примеров;
  - 69 упражнений: choice, predict, fill, find_error, order_lines, code;
  - проверка ответов, подсказки, завершение урока, разблокировка следующего.
- Этап 4–5: базовые XP, освоение навыков и очередь повторения — готово.
  - XP начисляется за упражнения и уроки, показывается в шапке.
  - Навыки обновляются после упражнений, видны на главной.
  - После урока создаётся повторение; на главной есть «Что освежить».
  - Страница «Прогресс»: радиарная карта навыков, слабые темы, достижения, история XP.
- Соревнования: CTF, CTI, алгоритмы, хакатоны, олимпиады и другое — готово.
  - каталог, задания, ответы/код/файлы, скрытые тесты авторов, таблица результатов;
  - code-задания проверяются в bubblewrap, если он есть на хостинге; иначе решение уходит автору.
- Не готово: серверный runner для курсовых code-задач, Course Builder, полноценные проекты с ревью.

Подробное ТЗ и архитектура: `~/port52-learning/docs/`.
