# Architecture

## Components

- sample_app: vulnerable-event source and HTTP request generator target.
- logstash: ingestion and transform pipeline.
- elasticsearch: storage and search backend.
- kibana: investigator UI for log exploration.
- analysis_service: periodic detection and optional AI-assisted alert triage.
- alerting_service: Redis subscriber for alert notifications.
- dashboard: Streamlit UI for near-real-time metrics.
- redis: pub/sub transport between analysis and alerting services.

## Data flow

1. Requests hit sample_app.
2. Logs are forwarded to logstash.
3. logstash writes normalized events into Elasticsearch.
4. analysis_service polls logs-\* and writes alerts to alerts index.
5. analysis_service can enrich alerts with AI analysis when GROQ_API_KEY is configured.
6. alerting_service listens on Redis alerts channel and emits notifications.
7. dashboard visualizes logs and alerts.

## Security model

- Authentication to Elasticsearch is mandatory via environment variables.
- SQL authentication path in sample_app uses parameterized queries.
- Internal service communication remains container-network scoped by docker compose.

## Extensibility

The extensions directory includes optional beats and fleet components for additional telemetry sources.
