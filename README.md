# Бронирование переговорных комнат

FastAPI, PostgreSQL. Поиск комнат по оборудованию, свободные интервалы и бронирование.

## Запуск

При первом запуске задайте пароль базы в `.env`. Остальные настройки есть в [.env.example](.env.example).

```bash
test -f .env || echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env
docker compose up -d --build --wait
```

Миграции применяются при старте. [Swagger UI](http://localhost:8000/docs) · [Учебные аккаунты](ЗАДАНИЕ.md#первоначальные-данные-в-базе)

## Тесты

Python 3.12, запущенный Compose с локальной заглушкой календаря.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-test.txt
pytest -q
```
