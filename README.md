# Credits & generations service

Мини-сервис «кредиты и генерации»: пополнение баланса, списание за генерацию,
возврат кредитов при ошибке провайдера. Стек: Python 3.12, FastAPI, SQLAlchemy 2 (async), PostgreSQL, Alembic.

## Запуск

Нужны Docker и Docker Compose. Одна команда:

```bash
docker compose up -d --build
```

(или `make up`). Миграции применяются автоматически при старте backend.

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs

`.env` не обязателен. Чтобы поменять порты или параметры БД: `cp default.env .env` и отредактировать.

## Тесты

Тесты запускаются внутри контейнера против настоящего PostgreSQL:

```bash
make test
```

## Команды make

- `up` / `rebuild` / `down` — сборка и запуск / пересборка / остановка
- `destroy` — остановка с удалением данных БД
- `logs`, `app-bash`, `psql`
- `test`, `lint`
- `autogenerate m="msg"`, `upgrade`, `downgrade`, `alembic c="..."`

## Структура

- `backend/app/core/` — конфиг, подключение к БД, базовые модели
- `backend/app/modules/billing/` — баланс, пополнения, журнал операций
- `backend/app/modules/generations/` — задачи генерации
- `backend/alembic/` — миграции
- `backend/tests/` — тесты
