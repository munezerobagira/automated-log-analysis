from fastapi import FastAPI
import os
from elasticsearch import Elasticsearch
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from analyzer import AlertAnalyzer

app = FastAPI()

# Connect to Elasticsearch
es_host = os.environ.get('ELASTICSEARCH_HOST', 'localhost')
es_user = os.environ.get('ELASTICSEARCH_USERNAME', 'elastic')
es_password = os.environ.get('ELASTICSEARCH_PASSWORD', 'changeme')

es = Elasticsearch(
    [f'http://{es_host}:9200'],
    basic_auth=(es_user, es_password)
)

# Initialize Analyzer and Scheduler
analyzer = AlertAnalyzer(es)
scheduler = AsyncIOScheduler()

@app.on_event("startup")
async def startup_event():
    # Start the periodic analysis
    # Run every 30 seconds to be responsive during demo
    scheduler.add_job(analyzer.run_analysis_cycle, 'interval', seconds=30)
    scheduler.start()
    print("Scheduler started. Detection running every 30s.")

@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()
    print("Scheduler shut down.")

@app.get("/")
def read_root():
    return {"status": "Analysis Service Running (Polling Mode)"}
