# Этап 1. Установка зависимостей
FROM python:3.12 AS builder

WORKDIR /build

# Создаём виртуальное окружение
RUN python -m venv /opt/venv

# Копируем зависимости и локальные пакеты
COPY requirements.txt .
COPY packages/ /packages/

# Устанавливаем зависимости в виртуальное окружение
RUN /opt/venv/bin/pip install --no-cache-dir --no-index --find-links=/packages -r requirements.txt


# Этап 2. Запуск приложения
FROM python:3.12-slim AS runtime

WORKDIR /app

# Создаём непривилегированного пользователя
RUN useradd --create-home --uid 10001 appuser

# Копируем виртуальное окружение из первого этапа
COPY --from=builder /opt/venv /opt/venv

# Копируем исходный код приложения
COPY app/ ./app/
COPY scripts/ ./scripts/

# Настраиваем окружение
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Передаём права пользователю приложения
RUN chown -R appuser:appuser /app

USER appuser

# Проверка доступности API
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

# Запуск FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
