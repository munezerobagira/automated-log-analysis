import unittest
from unittest.mock import MagicMock, patch
import json
from analyzer import AlertAnalyzer

class TestAlertAnalyzer(unittest.TestCase):
    def setUp(self):
        self.mock_es = MagicMock()
        self.analyzer = AlertAnalyzer(self.mock_es)
        # Mock OpenAI client
        self.analyzer.client = MagicMock()

    def test_fetch_open_alerts(self):
        self.mock_es.search.return_value = {
            'hits': {
                'hits': [{'id': '1', '_source': {'status': 'open'}}]
            }
        }
        alerts = self.analyzer.fetch_open_alerts()
        self.assertEqual(len(alerts), 1)
        self.mock_es.search.assert_called_once()

    def test_analyze_alert_close(self):
        alert_doc = {'_id': '1', '_source': {'alert_type': 'Test Alert', 'status': 'open'}}
        
        # Mock OpenAI response for closing alert
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps({
            "classification": "False Positive",
            "reasoning": "Test reasoning",
            "action": "Close",
            "rule_improvement": "Improve rule"
        })
        self.analyzer.client.chat.completions.create.return_value = mock_response

        self.analyzer.analyze_alert(alert_doc)

        # Verify ES update called with status closed
        self.mock_es.update.assert_called_with(
            index="alerts",
            id='1',
            body={
                "doc": {
                    "ai_analysis": {
                        "classification": "False Positive",
                        "reasoning": "Test reasoning",
                        "action": "Close",
                        "rule_improvement": "Improve rule"
                    },
                    "status": "closed"
                }
            }
        )

    def test_analyze_alert_investigate(self):
        alert_doc = {'_id': '2', '_source': {'alert_type': 'Real Alert', 'status': 'open'}}
        
        # Mock OpenAI response for investigating alert
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps({
            "classification": "True Positive",
            "reasoning": "Real threat",
            "action": "Investigate",
            "rule_improvement": "None"
        })
        self.analyzer.client.chat.completions.create.return_value = mock_response

        self.analyzer.analyze_alert(alert_doc)

        # Verify ES update called without status change (or just analysis update)
        self.mock_es.update.assert_called_with(
            index="alerts",
            id='2',
            body={
                "doc": {
                    "ai_analysis": {
                        "classification": "True Positive",
                        "reasoning": "Real threat",
                        "action": "Investigate",
                        "rule_improvement": "None"
                    }
                }
            }
        )

if __name__ == '__main__':
    unittest.main()
