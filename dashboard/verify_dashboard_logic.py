from elasticsearch import Elasticsearch
import os

es = Elasticsearch(
    ['http://localhost:9200'],
    basic_auth=('elastic', 'changeme')
)

def get_counts():
    try:
        logs_count = es.count(index="*", body={"query": {"match_all": {}}})['count']
        if es.indices.exists(index="alerts"):
            alerts_count = es.count(index="alerts", body={"query": {"match_all": {}}})['count']
        else:
            alerts_count = 0
        return logs_count, alerts_count
    except Exception as e:
        print(f"Error connecting to Elasticsearch: {e}")
        return 0, 0

def get_severity_counts():
    try:
        if not es.indices.exists(index="alerts"):
            return {}
        
        res = es.search(index="alerts", body={
            "size": 0,
            "aggs": {
                "severity_counts": {
                    "terms": {
                        "field": "severity.keyword"
                    }
                }
            }
        })
        buckets = res['aggregations']['severity_counts']['buckets']
        return {b['key']: b['doc_count'] for b in buckets}
    except Exception as e:
        print(f"Error getting severity counts: {e}")
        return {}

print("Verifying Dashboard Logic...")
logs_total, alerts_total = get_counts()
print(f"Total Logs: {logs_total}")
print(f"Security Alerts: {alerts_total}")

severity_counts = get_severity_counts()
print("Severity Breakdown:")
for severity, count in severity_counts.items():
    print(f"  {severity}: {count}")

if alerts_total > 0 and severity_counts:
    print("\nSUCCESS: Alerts found and severity aggregation works.")
else:
    print("\nFAILURE: No alerts found or aggregation failed.")
