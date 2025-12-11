from elasticsearch import Elasticsearch
import datetime
import os

es = Elasticsearch(
    ['http://localhost:9200'],
    basic_auth=('elastic', 'changeme')
)

alert = {
    "timestamp": datetime.datetime.now().isoformat(),
    "alert_type": "Test Security Alert",
    "details": {"message": "This is a test alert generated for verification."},
    "severity": "High",
    "status": "open"
}

try:
    res = es.index(index="alerts", document=alert)
    print(f"Alert created: {res['result']}")
    print(f"Alert ID: {res['_id']}")
    
    # Refresh index to make it immediately searchable
    es.indices.refresh(index="alerts")
except Exception as e:
    print(f"Error creating alert: {e}")
