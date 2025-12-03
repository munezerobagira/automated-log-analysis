import redis
import json
import os

redis_host = os.environ.get('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, db=0)

def listen_for_alerts():
    print("Alerting Service Listening...")
    pubsub = r.pubsub()
    pubsub.subscribe('alerts')
    
    for message in pubsub.listen():
        if message['type'] == 'message':
            alert_data = json.loads(message['data'])
            send_notification(alert_data)

def send_notification(alert_data):
    print(f"!!! ALERT RECEIVED !!!")
    print(f"Type: {alert_data.get('alert_type')}")
    print(f"Severity: {alert_data.get('severity')}")
    print(f"Details: {alert_data.get('details')}")
    # Here we would send email, Slack message, PagerDuty, etc.

if __name__ == "__main__":
    listen_for_alerts()
