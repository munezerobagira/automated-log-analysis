# Automated Log Analysis and Alerting

This project demonstrates deploying an ELK stack with an automated security agent that works 24/7 reviewing logs. Built with ELK, Redis, and custom Python services, it ingests application logs, detects suspicious behaviors, generates alerts, and visualizes activity for incident response demos.

## Why this project

- Demonstrates end-to-end log-driven detection and alerting.
- Combines rule-based anomaly detection with optional AI-assisted triage.
- Uses an always-on analysis agent that continuously reviews incoming logs.

## Documentation

- Quick demo flow: [QUICKSTART.md](QUICKSTART.md)
- Full setup guide: [SETUP.md](SETUP.md)
- System design: [ARCHITECTURE.md](ARCHITECTURE.md)
- Testing and quality: [TESTING.md](TESTING.md)
- Contribution standards: [CONTRIBUTING.md](CONTRIBUTING.md)

## Core stack

- Elasticsearch: indexed storage for logs and alerts
- Logstash: ingestion and normalization pipeline
- Kibana: investigative UI for queries and dashboards
- Redis: pub/sub event transport for alert fan-out
- analysis_service: periodic detection and optional AI triage
- alerting_service: alert subscriber and notifier stub
- dashboard: Streamlit metrics and alert visibility
- sample_app: event source generating realistic security signals

## Quick start

1. Start services:

```bash
docker compose up --build -d
```

2. Initialize setup profile:

```bash
docker compose --profile=setup up setup
```

3. Generate events:

```bash
python attack_simulation.py
```

4. Validate alerts:

```bash
python generate_test_alert.py
```

## Service URLs

- Sample App: http://localhost:6500
- Kibana: http://localhost:5601
- Dashboard: http://localhost:8501
- Elasticsearch: http://localhost:9200

## Security notes

- Elasticsearch authentication is required and provided through environment variables.
- Secrets should never be hardcoded.
- SQL authentication path in sample_app is parameterized to prevent injection.

## Quality gates

Run before submission:

```bash
black --check .
ruff check .
mypy analysis_service alerting_service dashboard sample_app attack_simulation.py generate_test_alert.py
pytest
bandit -r analysis_service alerting_service dashboard sample_app -ll
```
