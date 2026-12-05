"""Тесты идут против настоящего PostgreSQL, но в отдельной базе <POSTGRES_DB>_test.

Почему не SQLite и не мок: защита от гонок держится на механизмах Postgres —
блокировке строки в UPDATE, SELECT ... FOR UPDATE, ON CONFLICT, CHECK и UNIQUE.
Без настоящей БД тест на параллельное списание ничего бы не проверил.
"""

import os

# Подменяем имя БД ДО импорта app: settings читаются при импорте app.core.config.
# Переменные окружения приоритетнее .env, так что рабочая база тестам недоступна.
_MAIN_DB = os.environ["POSTGRES_DB"]
TEST_DB = f"{_MAIN_DB}_test"
os.environ["POSTGRES_DB"] = TEST_DB

import psycopg  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.db import async_engine  # noqa: E402
from app.main import app  # noqa: E402

assert settings.POSTGRES_DB == TEST_DB != _MAIN_DB, "Tests must never touch the main database"


def _recreate_test_database() -> None:
    """Каждый прогон начинается с чистой базы. CREATE/DROP DATABASE нельзя выполнять
    внутри транзакции, поэтому отдельное соединение с autocommit к основной базе."""
    with psycopg.connect(
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        dbname=_MAIN_DB,
        autocommit=True,
    ) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{TEST_DB}"')


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    _recreate_test_database()
    # Схему создают настоящие миграции, а не create_all: заодно проверяем и их
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
async def clean_tables(test_database: None) -> None:
    """Очистка перед каждым тестом. Не откат транзакции: в тестах на гонки запросы
    идут через разные соединения и коммитят по-настоящему."""
    async with async_engine.begin() as conn:
        await conn.execute(text("TRUNCATE operation, generation, account"))


@pytest.fixture
async def client() -> AsyncClient:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
