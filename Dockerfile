# Build the React + TypeScript frontend.
FROM node:22-alpine AS frontend-build

WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Runtime API image.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY app/requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch==2.14.0+cpu" \
    && python -m pip install --default-timeout=120 --retries=5 -r requirements.txt

COPY app/ ./app/

# Seed reproducible synthetic domain databases into the image.
# The original sample.db remains unchanged for legacy API clients.
RUN python app/demo/seed_domain_demos.py \
    && python app/demo/seed_retail_demo.py

COPY --from=frontend-build /frontend/dist ./app/frontend_dist/

# The application writes audit events to /tmp by default in containers.
ENV QUERYMIND_AUDIT_LOG_PATH=/tmp/querymind-audit.log

RUN useradd --create-home --uid 10001 querymind \
    && chown -R querymind:querymind /app
USER querymind

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
