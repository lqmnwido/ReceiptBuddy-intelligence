FROM python:3.12-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc git && \
    rm -rf /var/lib/apt/lists/*

# Copy local common library (avoids dependency on GitHub repo for schema changes)
COPY common/ /app/common/

COPY services/intelligence/ /app/services/intelligence/

RUN pip install --no-cache-dir -r /app/services/intelligence/requirements.txt && \
    pip install -e /app/common

ENV PYTHONPATH=/app

EXPOSE 8004

CMD ["uvicorn", "services.intelligence.app.main:app", "--host", "0.0.0.0", "--port", "8004"]
