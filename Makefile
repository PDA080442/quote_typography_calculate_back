.PHONY: up migrate down

##  Собрать проект
up:
	docker compose up --build

##  Накатить миграции 
migrate:
	docker compose exec django python manage.py migrate

##  Остановить 
down:
	docker compose down