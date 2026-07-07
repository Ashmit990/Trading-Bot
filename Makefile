.PHONY: install install-dev test lint format typecheck run-market run-limit docker-build clean

install:
	pip install -r requirements.txt
	pip install -e .

test:
	pytest

lint:
	ruff check src tests

format:
	black src tests

typecheck:
	mypy src

run-market:
	trading-bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

run-limit:
	trading-bot --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

docker-build:
	docker build -t trading-bot .

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov build dist *.egg-info
