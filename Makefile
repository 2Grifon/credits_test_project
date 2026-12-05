docker_compose := docker compose -f docker-compose.yml
backend_exec := $(docker_compose) exec backend

.PHONY: up rebuild down destroy logs app-bash psql test lint alembic autogenerate upgrade downgrade

# Сборка и запуск (миграции применяются при старте backend)
up:
	$(docker_compose) up -d --build $(c)

rebuild:
	$(docker_compose) up -d --build --force-recreate $(c)

down:
	$(docker_compose) down $(c)

# Остановить и удалить вместе с данными БД
destroy:
	$(docker_compose) down -v --rmi local $(c)

logs:
	$(docker_compose) logs --tail=1000 -f $(c)

app-bash:
	$(backend_exec) bash

psql:
	$(docker_compose) exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

# Тесты гоняются внутри контейнера против настоящего PostgreSQL
test:
	$(backend_exec) pytest $(c)

lint:
	$(backend_exec) sh -c "black --check . && flake8 ."

# Alembic
alembic:
	$(backend_exec) alembic $(c)

autogenerate:
	$(backend_exec) alembic revision --autogenerate -m "$(m)"

upgrade:
	$(backend_exec) alembic upgrade head

downgrade:
	$(backend_exec) alembic downgrade -1
