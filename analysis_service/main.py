from fastapi import FastAPI, BackgroundTasks
import redis
import json
import os
import asyncio
from elasticsearch import Elasticsearch
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from analyzer import AlertAnalyzer

app = FastAPI()

# Connect to Redis and Elasticsearch
redis_host = os.environ.get('REDIS_HOST', 'localhost')
es_host = os.environ.get('ELASTICSEARCH_HOST', 'localhost')
es_user = os.environ.get('ELASTICSEARCH_USERNAME', 'elastic')
es_password = os.environ.get('ELASTICSEARCH_PASSWORD', 'changeme')

r = redis.Redis(host=redis_host, port=6379, db=0)
es = Elasticsearch(
    [f'http://{es_host}:9200'],
    basic_auth=(es_user, es_password)
)

# Initialize Analyzer and Scheduler
analyzer = AlertAnalyzer(es)
scheduler = AsyncIOScheduler()

@app.on_event("startup")
async def startup_event():
    # Start the background listener
    asyncio.create_task(listen_to_logs())
    
    # Start the periodic analysis
    scheduler.add_job(analyzer.run_analysis_cycle, 'interval', minutes=5)
    scheduler.start()
    print("Scheduler started.")

@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()
    print("Scheduler shut down.")

async def listen_to_logs():
    print("Analysis Service Listening...")
    pubsub = r.pubsub()
    pubsub.subscribe('parsed_logs')
    
    for message in pubsub.listen():
        if message['type'] == 'message':
            log_data = json.loads(message['data'])
            await analyze_log(log_data)

async def analyze_log(log_data):
    print(f"Analyzing log: {log_data}")
    # Simulate AI Analysis (e.g., call OpenAI API here)
    # For now, simple rule-based anomaly detection
    
    is_anomaly = False
    if "error" in log_data.get('message', '').lower():
        is_anomaly = True
    
    if is_anomaly:
        alert = {
            "timestamp": log_data['timestamp'],
            "alert_type": "Anomaly Detected",
            "details": log_data,
            "severity": "High",
            "status": "open" # Initialize status as open
        }
        # Push to Alerting Service via Redis
        r.publish('alerts', json.dumps(alert))
        print(f"Alert triggered: {alert}")
        
        # Index alert to Elasticsearch
        try:
            es.index(index="alerts", document=alert)
        except Exception as e:
            print(f"Failed to index alert: {e}")

@app.get("/")
def read_root():
    return {"status": "Analysis Service Running"}
