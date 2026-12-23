FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
RUN pip install --no-cache-dir .

RUN useradd --create-home app && chown app /app
USER app

CMD ["uvicorn", "--factory", "attendance.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
