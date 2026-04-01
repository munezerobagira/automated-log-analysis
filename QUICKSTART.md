# Quickstart (MLH Demo)

This quickstart gives you a reproducible 5-minute demo flow.

## 1. Start the stack

```bash
docker compose up --build -d
```

## 2. Initialize Elasticsearch setup jobs

```bash
docker compose --profile=setup up setup
```

## 3. Verify core services

Open:

- Sample App: http://localhost:6500
- Kibana: http://localhost:5601
- Dashboard: http://localhost:8501
- Elasticsearch: http://localhost:9200

## 4. Generate security events

```bash
python attack_simulation.py
```

## 5. Validate alerts

Option A: generate one synthetic alert

```bash
python generate_test_alert.py
```

Option B: inspect live alerts in dashboard and Kibana.

## 6. Judge walkthrough

- Show login traffic in sample app.
- Show log ingestion in Kibana.
- Show generated alerts in dashboard.
- Explain rule-based detection plus optional AI triage in analysis service.

## Expected outcome

You should observe:

- New log documents in Elasticsearch indices matching logs-\*.
- Alerts in alerts index.
- Dashboard metrics increasing for log and alert counts.
