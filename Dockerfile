FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AEGIS_HOST=0.0.0.0 \
    AEGIS_PORT=8080 \
    AEGIS_DATABASE=/data/aegis.db

WORKDIR /app
COPY . .

RUN useradd --create-home --uid 10001 aegis && mkdir -p /data && chown -R aegis:aegis /app /data
USER aegis

EXPOSE 8080
CMD ["python3", "run.py"]
