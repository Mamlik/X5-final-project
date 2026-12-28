FROM python:3.12.12-slim-bookworm AS build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12.12-slim-bookworm
COPY --from=build /install /usr/local
WORKDIR /srv
RUN useradd --create-home app
COPY app app
COPY migrations migrations
COPY stub_calendar stub_calendar
COPY alembic.ini openapi.yaml ./
USER app
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
