# LUMI — International Magical Language Academy

Telegram Mini App для изучения языков. Уроки, грамматика, словарь и тренировка хранятся на сервере. Опыт за игру не заменяет уровень CEFR.

## Что работает

- Вход через Telegram `initData` с проверкой подписи на сервере.
- Гостевой вход, если приложение открыто вне Telegram.
- Локальный вход разработчика только при `APP_ENV=development`.
- Девять языков, уроки, грамматика, словарь и тренировка.
- Кабинет ученика: имя, образ, опыт и монеты.

## Локальный запуск

База: PostgreSQL на `localhost:5433`, база `lumi_academy`. Скопируйте `.env.example` в `.env` и укажите локальные значения.

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8010
```

```powershell
cd frontend
npm install
npm run dev
```

Открыть http://127.0.0.1:5173.

## Выкладка

Сайт и сервер можно выложить отдельно на Railway. База — Neon Postgres.

Сервер: корневая папка репозитория, сборка через `backend/Dockerfile`.

- `DATABASE_URL` — строка Neon с `sslmode=require`
- `APP_ENV=production`
- `FRONTEND_ORIGIN` — публичный адрес сайта

Сайт: корневая папка `frontend`, сборка через `frontend/Dockerfile`.

- `VITE_API_URL` — публичный адрес сервера, задаётся до сборки

После первого запуска пустая база Neon получает схему и уроки автоматически.
