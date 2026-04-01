import json
import logging
import os
from datetime import datetime
from typing import Any

from elasticsearch import Elasticsearch
from groq import Groq


logger = logging.getLogger(__name__)


class AlertAnalyzer:
    def __init__(self, es_client: Elasticsearch):
        self.es = es_client
        self.groq_api_key = os.environ.get("GROQ_API_KEY")
        self.duplicate_window = os.environ.get("ALERT_DUPLICATE_WINDOW", "now-1m")
        self.bruteforce_threshold = int(os.environ.get("BRUTEFORCE_THRESHOLD", "5"))
        self.client: Groq | None = None

        if self.groq_api_key:
            self.client = Groq(api_key=self.groq_api_key)
        else:
            logger.warning("GROQ_API_KEY not set. AI analysis will be skipped.")

    def create_alert(self, alert_type: str, description: str, log_data: dict[str, Any]) -> None:
        """Create an alert unless a recent duplicate already exists."""
        if not alert_type or not description:
            logger.warning("Skipping alert creation due to missing alert_type or description")
            return

        query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"alert_type": alert_type}},
                        {"range": {"timestamp": {"gte": self.duplicate_window}}},
                    ]
                }
            }
        }

        try:
            duplicates = self.es.search(index="alerts", body=query)
            if duplicates.get("hits", {}).get("hits"):
                logger.info("Skipping duplicate alert: %s", alert_type)
                return
        except Exception as e:
            logger.debug("Duplicate check failed, continuing alert creation: %s", e)

        alert = {
            "timestamp": datetime.utcnow().isoformat(),
            "alert_type": alert_type,
            "description": description,
            "source_log": log_data,
            "status": "open",
            "severity": "high",
        }

        try:
            self.es.index(index="alerts", document=alert)
            logger.info("Created new alert: %s", alert_type)
        except Exception as e:
            logger.exception("Failed to create alert %s: %s", alert_type, e)

    def detect_anomalies(self) -> None:
        """Query recent logs and create alerts for suspicious patterns."""
        logger.info("Running detection logic")

        query_sqli = {
            "query": {
                "bool": {
                    "should": [
                        {"match": {"message": "union select"}},
                        {"match": {"message": "sleep("}},
                        {"match": {"message": "or 1=1"}},
                    ],
                    "minimum_should_match": 1,
                }
            }
        }

        try:
            response = self.es.search(index="logs-*", body=query_sqli)
            for hit in response.get("hits", {}).get("hits", []):
                log = hit.get("_source", {})
                self.create_alert(
                    "SQL Injection Attempt",
                    f"Potential SQL Injection detected in log: {log.get('message', 'N/A')}",
                    log,
                )
        except Exception as e:
            logger.exception("Detection error (SQLi): %s", e)

        query_bf = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"log_type": "app_event"}},
                        {"match": {"status": "failed"}},
                        {"range": {"@timestamp": {"gte": self.duplicate_window}}},
                    ]
                }
            }
        }

        try:
            hits = self.es.search(index="logs-*", body=query_bf).get("hits", {}).get("hits", [])
            if len(hits) > self.bruteforce_threshold:
                self.create_alert(
                    "Brute Force Attack",
                    f"Multiple failed logins detected ({len(hits)} attempts)",
                    hits[0].get("_source", {}),
                )
        except Exception as e:
            logger.exception("Detection error (BF): %s", e)

        query_dt = {
            "query": {
                "bool": {
                    "should": [
                        {"wildcard": {"url_path.keyword": "*../*"}},
                        {"wildcard": {"url_path.keyword": "*..\\*"}},
                        {"wildcard": {"message.keyword": "*../*"}},
                        {"wildcard": {"message.keyword": "*..\\*"}},
                    ],
                    "minimum_should_match": 1,
                    "filter": [
                        {"range": {"@timestamp": {"gte": self.duplicate_window}}}
                    ],
                }
            }
        }

        try:
            response = self.es.search(index="logs-*", body=query_dt)
            hits = response.get("hits", {}).get("hits", [])
            if hits:
                first_hit = hits[0].get("_source", {})
                self.create_alert(
                    "Directory Traversal Attempt",
                    "Directory traversal pattern detected in log: "
                    f"{first_hit.get('url_path', first_hit.get('message', 'N/A'))}",
                    first_hit,
                )
        except Exception as e:
            logger.exception("Detection error (DT): %s", e)

    def fetch_open_alerts(self) -> list[dict[str, Any]]:
        """Fetch open alerts from Elasticsearch."""
        query = {
            "query": {
                "bool": {
                    "must_not": [
                        {"term": {"status.keyword": "closed"}},
                    ]
                }
            }
        }

        try:
            response = self.es.search(index="alerts", body=query, size=10)
            return response.get("hits", {}).get("hits", [])
        except Exception as e:
            logger.exception("Error fetching alerts: %s", e)
            return []

    def analyze_alert(self, alert_doc: dict[str, Any]) -> None:
        """Analyze a single alert using Groq."""
        if not self.client:
            return

        alert = alert_doc.get("_source", {})
        if "ai_analysis" in alert:
            return

        alert_id = alert_doc.get("_id", "unknown")
        logger.info("Analyzing alert %s: %s", alert_id, alert.get("alert_type", "Unknown"))

        prompt = f"""
        You are a SOC analyst working on ElasticSearch LogStash and Kibana. Analyze the following alert and its details.
        
        Alert: {json.dumps(alert, indent=2, default=str)}
        
        Determine if this alert is a False Positive or a True Positive.
        If it is a False Positive, explain why and suggest it be closed.
        If it is a True Positive, provide actionable insights for the analyst.
        Also, suggest how the detection rule can be improved to reduce false positives or catch this better.
        When further queries are required base on field from alerts and use Kibana Query Language only.
        Respond in JSON format with the following keys:
        - "classification": "False Positive" or "True Positive"
        - "reasoning": "Explanation..."
        - "action": "Close" or "Investigate"
        - "rule_improvement": "Suggestion..."
        """

        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful security assistant. You must output valid JSON.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                model="openai/gpt-oss-20b",
                response_format={"type": "json_object"},
            )

            content = chat_completion.choices[0].message.content
            if not content:
                logger.warning("Empty AI response for alert %s", alert_id)
                return

            analysis = json.loads(content)

            self.handle_analysis_result(alert_id, alert, analysis)

        except json.JSONDecodeError as e:
            logger.error("Invalid AI JSON for alert %s: %s", alert_id, e)
        except Exception as e:
            logger.exception("Error analyzing alert %s: %s", alert_id, e)

    def handle_analysis_result(
        self, alert_id: str, alert: dict[str, Any], analysis: dict[str, Any]
    ) -> None:
        """Take action based on analysis."""
        logger.info("Analysis result for %s: %s", alert_id, analysis)

        update_doc = {
            "doc": {
                "ai_analysis": analysis
            }
        }

        if analysis.get("action") == "Close":
            update_doc["doc"]["status"] = "closed"
            logger.info("Auto-closing alert %s", alert_id)

        try:
            self.es.update(index="alerts", id=alert_id, body=update_doc)
        except Exception as e:
            logger.exception("Error updating alert %s: %s", alert_id, e)

    def run_analysis_cycle(self) -> None:
        """Main entry point for the periodic task."""
        logger.info("Starting analysis cycle")

        self.detect_anomalies()

        alerts = self.fetch_open_alerts()
        logger.info("Found %s open alerts", len(alerts))
        for alert in alerts:
            self.analyze_alert(alert)
