# Setup Guide

## Prerequisites

- Docker Desktop (or Docker Engine + Compose plugin)
- Python 3.11+ for local helper scripts

## Environment variables

Create .env in project root with at least:

```env
ELASTICSEARCH_HOST=localhost
ELASTICSEARCH_USERNAME=elastic
ELASTICSEARCH_PASSWORD=changeme
REDIS_HOST=redis
GROQ_API_KEY=
```

Notes:

- GROQ_API_KEY is optional; when not set, AI enrichment is skipped.
- For production use, replace default credentials immediately.

## Start services

```bash
docker compose up --build -d
docker compose --profile=setup up setup
```

## Local script setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r analysis_service/requirements.txt
pip install -r alerting_service/requirements.txt
pip install -r dashboard/requirements.txt
pip install -r sample_app/requirements.txt
```

## Health checks

```bash
curl -s http://localhost:9200
curl -s http://localhost:6500
curl -s http://localhost:5601
```

## Common issues

- Service startup race: retry after 20-30 seconds.
- No alerts visible: run python attack_simulation.py or python generate_test_alert.py.
- Auth failures to Elasticsearch: verify ELASTICSEARCH_PASSWORD in .env and container env.
