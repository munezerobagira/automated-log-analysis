import time
import json
import os
import redis

# Connect to Redis
redis_host = os.environ.get('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, db=0)

def process_logs():
    print("Parsing Service Started...")
    while True:
        # Simulate fetching raw logs from a queue (e.g., pushed by Fluentd or read from file)
        # For this demo, we'll just simulate generating a parsed log every 5 seconds
        # In a real scenario, Fluentd could push to Redis or Kafka, and we consume here.
        
        # Simulating a parsed log entry
        log_entry = {
            "timestamp": time.time(),
            "level": "INFO",
            "message": "User login successful",
            "user_id": "user_123",
            "ip": "192.168.1.1"
        }
        
        # Push to Redis channel for Analysis Service to consume
        r.publish('parsed_logs', json.dumps(log_entry))
        print(f"Published log: {log_entry}")
        
        time.sleep(5)

if __name__ == "__main__":
    process_logs()
