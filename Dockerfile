FROM python:3.12.16-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock .
RUN python -m pip install --disable-pip-version-check --no-cache-dir --no-deps --only-binary=:all: -r requirements.lock \
    && python -m pip check
COPY src/ /app/src/

WORKDIR /app/src
USER 10001:10001
CMD ["python", "-m", "guardrails"]
