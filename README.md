# Credits & generations service

Мини-сервис «кредиты и генерации»: пополнение баланса, списание за генерацию,
возврат кредитов при ошибке провайдера. Стек: Python 3.12, FastAPI, SQLAlchemy 2 (async), PostgreSQL, Alembic.

## Запуск

Нужны Docker и Docker Compose.

1. Создать `.env` из шаблона и задать `POSTGRES_PASSWORD`:

```bash
cp default.env .env
```

2. Собрать и запустить (или `make build`):

```bash
docker compose up -d --build
```

Миграции применяются автоматически при старте backend. Без `.env` или с пустым
`POSTGRES_PASSWORD` compose откажется запускаться: значений по умолчанию для БД нет намеренно.

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs

## Тесты

Тесты запускаются в одноразовом контейнере, без БД (доступ к PostgreSQL из тестов отключён):

```bash
make test
```

## Команды make

- `build` / `rebuild` / `up` / `down` / `reup` — сборка и запуск / пересборка / запуск без сборки / остановка / перезапуск со сборкой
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
