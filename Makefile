.PHONY: up migrate down flake8 mypy

##  Собрать проект
up:
	docker compose up --build

##  Накатить миграции 
migrate:
	docker compose exec django python manage.py migrate

##  Остановить 
down:
	docker compose down

##  Запустить flake8
flake8:
	docker compose exec django flake8 .

##  Запустить mypy
mypy:
	docker compose exec django mypy .


