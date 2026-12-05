import os

# Тесты не должны ходить в настоящую БД. Переменные окружения выше по приоритету, чем .env,
# поэтому подменяем настройки до импорта app: любое обращение к БД упадёт с ошибкой
# подключения к несуществующему хосту. Временное решение, пока нет моковой БД.
os.environ.update(
    POSTGRES_HOST="db-disabled-in-tests.invalid",
    POSTGRES_PORT="5432",
    POSTGRES_USER="test",
    POSTGRES_PASSWORD="test",
    POSTGRES_DB="test",
)
