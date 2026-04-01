import logging
import os

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from elasticsearch import Elasticsearch
from fastapi import FastAPI

from analyzer import AlertAnalyzer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI()

es_host = os.environ.get("ELASTICSEARCH_HOST", "localhost")
es_user = os.environ.get("ELASTICSEARCH_USERNAME", "elastic")
es_password = os.environ.get("ELASTICSEARCH_PASSWORD")

if not es_password:
    raise RuntimeError("ELASTICSEARCH_PASSWORD must be set for analysis_service")

es = Elasticsearch(
    [f"http://{es_host}:9200"],
    basic_auth=(es_user, es_password),
)

analyzer = AlertAnalyzer(es)
scheduler = AsyncIOScheduler()


@app.on_event("startup")
async def startup_event():
    scheduler.add_job(analyzer.run_analysis_cycle, "interval", seconds=30)
    scheduler.start()
    logger.info("Scheduler started. Detection runs every 30 seconds.")


@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()
    logger.info("Scheduler shut down.")


@app.get("/")
def read_root() -> dict[str, str]:
    return {"status": "Analysis Service Running (Polling Mode)"}
