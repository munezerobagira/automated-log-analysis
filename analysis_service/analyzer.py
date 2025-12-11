import os
import json
from elasticsearch import Elasticsearch
from groq import Groq
from datetime import datetime, timedelta

class AlertAnalyzer:
    def __init__(self, es_client: Elasticsearch):
        self.es = es_client
        self.groq_api_key = os.environ.get('GROQ_API_KEY')
        if self.groq_api_key:
            self.client = Groq(api_key=self.groq_api_key)
        else:
            print("Warning: GROQ_API_KEY not set. AI analysis will be skipped.")
            self.client = None

    def create_alert(self, alert_type, description, log_data):
        """Creates an alert in the 'alerts' index if a similar one doesn't exist recently."""
        # Check for duplication to avoid spamming
        # Simple check: search for alerts of same type in last minute
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"alert_type": alert_type}},
                        {"range": {"timestamp": {"gte": "now-1m"}}}
                    ]
                }
            }
        }
        try:
            duplicates = self.es.search(index="alerts", body=query)
            print(f"Skipping duplicate alert: {alert_type}", flush=True)
        except Exception as e:
            # Index might not exist yet
            pass

        alert = {
            "timestamp": datetime.utcnow().isoformat(),
            "alert_type": alert_type,
            "description": description,
            "source_log": log_data,
            "status": "open",
            "severity": "high"
        }
        
        try:
            self.es.index(index="alerts", document=alert)
            print(f"Created new alert: {alert_type}")
        except Exception as e:
            print(f"Failed to create alert: {e}")

    def detect_anomalies(self):
        """Query recent logs to detect attacks."""
        print("Running detection logic...")
        # Look for SQL Injection patterns in logs
        # This simulates a "Rule Engine"

        # SQL Injection Detection
        query_sqli = {
            "query": {
                "bool": {
                    "should": [
                        {"match": {"message": "union select"}},
                        {"match": {"message": "sleep("}},
                        {"match": {"message": "or 1=1"}}
                    ],
                    "minimum_should_match": 1
                }
            }
        }
        try:
            response = self.es.search(index="logs-*", body=query_sqli)
            for hit in response['hits']['hits']:
                log = hit['_source']
                self.create_alert("SQL Injection Attempt",
                                  f"Potential SQL Injection detected in log: {log.get('message', 'N/A')}",
                                  log)
        except Exception as e:
            print(f"Detection Error (SQLi): {e}", flush=True)

        # 2. Brute Force Detection
        # Check for multiple failures from same IP (simplified: just check for failed status)
        query_bf = {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"log_type": "app_event"}},
                        {"match": {"status": "failed"}},
                        {"range": {"@timestamp": {"gte": "now-1m"}}}
                    ]
                }
            }
        }

        try:
            hits = self.es.search(index="logs-*", body=query_bf)['hits']['hits']
            if len(hits) > 5: # Threshold
                 self.create_alert("Brute Force Attack",
                                  f"Multiple failed logins detected ({len(hits)} attempts)",
                                  hits[0]['_source']) # Attach sample log
        except Exception as e:
             print(f"Detection Error (BF): {e}", flush=True)

        # 3. Directory Traversal Detection
        # Look for patterns like '../' or '..\ ' in URL paths or messages
        query_dt = {
            "query": {
                "bool": {
                    "should": [
                        {"wildcard": {"url_path.keyword": "*../*"}},
                        {"wildcard": {"url_path.keyword": "*..\\*"}},
                        {"wildcard": {"message.keyword": "*../*"}},
                        {"wildcard": {"message.keyword": "*..\\*"}}
                    ],
                    "minimum_should_match": 1,
                    "filter": [
                        {"range": {"@timestamp": {"gte": "now-1m"}}}
                    ]
                }
            }
        }

        try:
            response = self.es.search(index="logs-*", body=query_dt)
            if response['hits']['hits']:
                first_hit = response['hits']['hits'][0]['_source']
                self.create_alert("Directory Traversal Attempt",
                                  f"Directory traversal pattern detected in log: {first_hit.get('url_path', first_hit.get('message', 'N/A'))}",
                                  first_hit)
        except Exception as e:
            print(f"Detection Error (DT): {e}", flush=True)
    def fetch_open_alerts(self):
        """Fetch open alerts from Elasticsearch."""
        query = {
            "query": {
                "bool": {
                    "must_not": [
                        {"term": {"status.keyword": "closed"}}
                    ]
                }
            }
        }
        
        try:
            response = self.es.search(index="alerts", body=query, size=10)
            return response['hits']['hits']
        except Exception as e:
            print(f"Error fetching alerts: {e}")
            return []

    def analyze_alert(self, alert_doc):
        """Analyze a single alert using Groq."""
        if not self.client:
            return

        alert = alert_doc['_source']
        if "ai_analysis" in alert: # Skip if already analyzed
            return

        alert_id = alert_doc['_id']
        
        print(f"Analyzing alert {alert_id}: {alert.get('alert_type', 'Unknown')}")

        # Construct prompt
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
                        "content": "You are a helpful security assistant. You must output valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model="openai/gpt-oss-20b", 
                response_format={"type": "json_object"},
            )
            
            content = chat_completion.choices[0].message.content
            analysis = json.loads(content)
            
            self.handle_analysis_result(alert_id, alert, analysis)
            
        except Exception as e:
            print(f"Error analyzing alert {alert_id}: {e}")

    def handle_analysis_result(self, alert_id, alert, analysis):
        """Take action based on analysis."""
        print(f"Analysis result for {alert_id}: {analysis}")
        
        # Update alert with analysis
        update_doc = {
            "doc": {
                "ai_analysis": analysis
            }
        }
        
        if analysis.get("action") == "Close":
            update_doc["doc"]["status"] = "closed"
            print(f"Auto-closing alert {alert_id}")

        try:
            self.es.update(index="alerts", id=alert_id, body=update_doc)
        except Exception as e:
            print(f"Error updating alert {alert_id}: {e}")

    def run_analysis_cycle(self):
        """Main entry point for the periodic task."""
        print("Starting analysis cycle...")
        
        # 1. Detect
        self.detect_anomalies()
        
        # 2. Analyze
        alerts = self.fetch_open_alerts()
        print(f"Found {len(alerts)} open alerts.")
        for alert in alerts:
            self.analyze_alert(alert)
