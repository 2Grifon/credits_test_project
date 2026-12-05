docker_compose := docker compose -f docker-compose.yml
backend_exec := $(docker_compose) exec backend

.PHONY: build rebuild up down reup destroy logs app-bash psql test lint alembic autogenerate upgrade downgrade

# Сборка и запуск (миграции применяются при старте backend)
build:
	$(docker_compose) up -d --build $(c)

rebuild:
	$(docker_compose) up -d --build --force-recreate $(c)

up:
	$(docker_compose) up -d $(c)

down:
	$(docker_compose) down $(c)

reup:
	$(docker_compose) down $(c)
	$(docker_compose) up -d --build $(c)

# Остановить и удалить вместе с данными БД
destroy:
	$(docker_compose) down -v --rmi local $(c)

logs:
	$(docker_compose) logs --tail=1000 -f $(c)

app-bash:
	$(backend_exec) bash

psql:
	$(docker_compose) exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

# Тесты в одноразовом контейнере против настоящего PostgreSQL, в отдельной базе
# <POSTGRES_DB>_test (пересоздаётся на каждый прогон). Postgres поднимется сам, если не запущен.
test:
	$(docker_compose) run --rm backend pytest $(c)

lint:
	$(backend_exec) sh -c "black --check . && flake8 ."

# Alembic
alembic:
	$(backend_exec) alembic $(c)

# --user: файл миграции создаётся от текущего пользователя хоста, а не от root
autogenerate:
	$(docker_compose) exec --user $$(id -u):$$(id -g) backend alembic revision --autogenerate -m "$(m)"

upgrade:
	$(backend_exec) alembic upgrade head

downgrade:
	$(backend_exec) alembic downgrade -1
