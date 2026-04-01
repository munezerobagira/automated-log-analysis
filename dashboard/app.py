import streamlit as st
from elasticsearch import Elasticsearch
import os
import pandas as pd
import time
from typing import Any

st.set_page_config(page_title="Log Analysis Dashboard", layout="wide")

es_host = os.environ.get('ELASTICSEARCH_HOST', 'localhost')
es_user = os.environ.get('ELASTICSEARCH_USERNAME', 'elastic')
es_password = os.environ.get('ELASTICSEARCH_PASSWORD')

if not es_password:
    st.error('ELASTICSEARCH_PASSWORD must be set.')
    st.stop()

es = Elasticsearch(
    [f'http://{es_host}:9200'],
    basic_auth=(es_user, es_password)
)

st.title("🛡️ Log Analysis & Incident Response System")


# Sidebar
st.sidebar.header("Controls")
refresh_rate = st.sidebar.slider("Refresh Rate (seconds)", 1, 60, 5)

# Metrics
col1, col2, col3 = st.columns(3)

def get_counts():
    try:
        logs_count = es.count(index="logs-*", body={"query": {"match_all": {}}})['count']
        # Check if alerts index exists first
        if es.indices.exists(index="alerts"):
            alerts_count = es.count(index="alerts", body={"query": {"match_all": {}}})['count']
        else:
            alerts_count = 0
        return logs_count, alerts_count
    except Exception as e:
        st.error(f"Error connecting to Elasticsearch: {e}")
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
        st.warning(f"Could not load severity counts: {e}")
        return {}

logs_total, alerts_total = get_counts()
severity_counts = get_severity_counts()

col1.metric("Total Logs", logs_total)
col2.metric("Security Alerts", alerts_total)
col3.metric("System Status", "Online")

# Severity Breakdown
if severity_counts:
    st.subheader("⚠️ Alert Severity Breakdown")
    cols = st.columns(len(severity_counts))
    for idx, (severity, count) in enumerate(severity_counts.items()):
        cols[idx].metric(f"{severity} Severity", count)

# Recent Alerts
st.subheader("🚨 Recent Alerts")
try:
    if not es.indices.exists(index="alerts"):
        st.info("No alerts index found yet.")
    else:
        res = es.search(index="alerts", body={"query": {"match_all": {}}, "sort": [{"timestamp": "desc"}], "size": 10})
        alerts = [hit['_source'] for hit in res['hits']['hits']]
        if alerts:
            st.table(pd.DataFrame(alerts))
        else:
            st.info("No alerts found.")
except Exception as e:
    st.error(f"Could not fetch alerts: {e}")

# Recent Logs
st.subheader("📜 Recent Logs")
try:
    res = es.search(index="*", body={"query": {"match_all": {}}, "sort": [{"@timestamp": "desc"}], "size": 10})
    logs = [hit['_source'] for hit in res['hits']['hits']]
    if logs:
        st.dataframe(pd.DataFrame(logs))
    else:
        st.info("No logs found.")
except Exception as e:
    st.warning(f"Could not fetch logs (Index might not exist yet): {e}")

time.sleep(refresh_rate)

