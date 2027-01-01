install:
	pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check src dags tests

docker-build:
	docker build -t database-connector-image .

k8s-apply:
	kubectl apply -f k8s/secret.example.yaml
	kubectl apply -f k8s/cronjob.yaml
