.PHONY: build run down bash

build:
	docker compose build

run:
	docker compose up

down:
	docker compose down

bash:
	docker compose exec api bash