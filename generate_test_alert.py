from elasticsearch import Elasticsearch
import datetime
import os

es_host = os.environ.get('ELASTICSEARCH_HOST', 'localhost')
es_user = os.environ.get('ELASTICSEARCH_USERNAME', 'elastic')
es_password = os.environ.get('ELASTICSEARCH_PASSWORD')

if not es_password:
    raise RuntimeError('ELASTICSEARCH_PASSWORD must be set')

es = Elasticsearch(
    [f'http://{es_host}:9200'],
    basic_auth=(es_user, es_password)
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
