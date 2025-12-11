import os
import json
from elasticsearch import Elasticsearch
from openai import OpenAI

class AlertAnalyzer:
    def __init__(self, es_client: Elasticsearch):
        self.es = es_client
        self.openai_api_key = os.environ.get('OPENAI_API_KEY')
        if self.openai_api_key:
            self.client = OpenAI(api_key=self.openai_api_key)
        else:
            print("Warning: OPENAI_API_KEY not set. AI analysis will be skipped.")
            self.client = None

    def fetch_open_alerts(self):
        """Fetch open alerts from Elasticsearch."""
        query = {
            "query": {
                "match": {
                    "status": "open" # Assuming alerts have a 'status' field, default might be missing so we might need to adjust
                }
            }
        }
        # If status field doesn't exist yet, we might want to fetch all and filter or assume all are open initially.
        # For now, let's assume we want to process alerts that haven't been 'closed'.
        # A better query might be to look for alerts without a 'status' or 'status' != 'closed'
        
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
            response = self.es.search(index="alerts", body=query, size=10) # Process 10 at a time
            return response['hits']['hits']
        except Exception as e:
            print(f"Error fetching alerts: {e}")
            return []

    def analyze_alert(self, alert_doc):
        """Analyze a single alert using OpenAI."""
        if not self.client:
            return

        alert = alert_doc['_source']
        alert_id = alert_doc['_id']
        
        print(f"Analyzing alert {alert_id}: {alert.get('alert_type', 'Unknown')}")

        # Construct prompt
        prompt = f"""
        You are a SOC analyst. Analyze the following alert and its details.
        
        Alert: {json.dumps(alert, indent=2)}
        
        Determine if this alert is a False Positive or a True Positive.
        If it is a False Positive, explain why and suggest it be closed.
        If it is a True Positive, provide actionable insights for the analyst.
        Also, suggest how the detection rule can be improved to reduce false positives or catch this better.
        
        Respond in JSON format with the following keys:
        - "classification": "False Positive" or "True Positive"
        - "reasoning": "Explanation..."
        - "action": "Close" or "Investigate"
        - "rule_improvement": "Suggestion..."
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful security assistant."},
                    {"role": "user", "content": prompt}
                ],
                response_format={ "type": "json_object" }
            )
            
            content = response.choices[0].message.content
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
        alerts = self.fetch_open_alerts()
        print(f"Found {len(alerts)} open alerts.")
        for alert in alerts:
            self.analyze_alert(alert)
