import streamlit as st
from elasticsearch import Elasticsearch
import os
import pandas as pd
import time

st.set_page_config(page_title="Log Analysis Dashboard", layout="wide")

es_host = os.environ.get('ELASTICSEARCH_HOST', 'localhost')
es_user = os.environ.get('ELASTICSEARCH_USERNAME', 'elastic')
es_password = os.environ.get('ELASTICSEARCH_PASSWORD', 'changeme')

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
        logs_count = es.count(index="fluentd*", body={"query": {"match_all": {}}})['count']
        alerts_count = es.count(index="alerts", body={"query": {"match_all": {}}})['count']
        return logs_count, alerts_count
    except:
        return 0, 0

logs_total, alerts_total = get_counts()

col1.metric("Total Logs", logs_total)
col2.metric("Total Alerts", alerts_total)
col3.metric("System Status", "Online")

# Recent Alerts
st.subheader("🚨 Recent Alerts")
try:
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
    res = es.search(index="fluentd*", body={"query": {"match_all": {}}, "sort": [{"@timestamp": "desc"}], "size": 10})
    logs = [hit['_source'] for hit in res['hits']['hits']]
    if logs:
        st.dataframe(pd.DataFrame(logs))
    else:
        st.info("No logs found.")
except Exception as e:
    st.warning(f"Could not fetch logs (Index might not exist yet): {e}")

time.sleep(refresh_rate)
st.experimental_rerun()
