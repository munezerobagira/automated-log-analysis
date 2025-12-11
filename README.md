# Log Analysis & Alerting System

This project implements a comprehensive log analysis and alerting system using the ELK stack (Elasticsearch, Logstash, Kibana) along with custom services for automated analysis and visualization. It includes a vulnerable sample application to generate logs for testing and demonstration purposes.

## Prerequisites

-   [Docker](https://www.docker.com/get-started)
-   [Docker Compose](https://docs.docker.com/compose/install/)

## How to Run

1.  Clone the repository (if you haven't already).
2.  Navigate to the project directory.
3.  Start the services using Docker Compose:

    ```bash
    docker-compose up --build
    ```


    This command will build the images for the custom services and start all containers defined in `docker-compose.yml`.

4.  Wait for a few moments for all services to initialize. The `sample-app` waits for Logstash to be ready before starting.

5.  Run setup script to initialize Elasticsearch:
```bash
docker compose up setup
``` 
## System Architecture

The system consists of the following services:

1.  **sample-app** (Port 6500): A vulnerable Flask application that generates logs.
2.  **logstash** (Ports 5000, 9600): Ingests logs from the sample app and other sources, processes them, and sends them to Elasticsearch.
3.  **elasticsearch** (Port 9200): Stores and indexes the logs.
4.  **kibana** (Port 5601): Provides a web interface for visualizing and searching logs in Elasticsearch.
5.  **analysis-service**: A FastAPI-based service that listens to logs via Redis (`parsed_logs` channel). It performs basic anomaly detection (flagging logs containing "error") and publishes alerts to Redis (`alerts` channel) and Elasticsearch (`alerts` index).
6.  **alerting-service**: A Python script that subscribes to the `alerts` channel on Redis. It simulates sending notifications (e.g., Email, Slack) by printing alert details to the console when an anomaly is detected.
7.  **dashboard** (Port 8501): A custom dashboard for visualizing analysis results and system status.
8.  **redis** (Port 6379): Acts as a message broker for decoupling log processing and alerting.

## Sample Application Details

The **sample-app** is a Python Flask application designed to demonstrate security vulnerabilities and log generation.

-   **Base URL**: `http://localhost:6500`
-   **Routes**:
    -   `/`: Home page.
    -   `/login`: A login page vulnerable to SQL Injection.

### How it Works

1.  **Logging**: The app is configured to send structured logs to Logstash via TCP on port 5000. It logs:
    -   **Nginx-like Access Logs**: Every request is logged with details like remote address, user agent, status code, etc.
    -   **Application Events**: Login attempts (success/failure) and SQL errors are logged with specific details.

2.  **Vulnerability**: The `/login` endpoint is intentionally vulnerable to SQL Injection.
    -   **Normal Usage**: You can log in with `admin`/`adminpass` or `user`/`userpass`.
    -   **Exploit**: You can bypass authentication using SQL injection payloads in the username field, e.g., `' OR '1'='1`.

    When you interact with the app, especially when attempting SQL injection, the app generates detailed logs that are captured by the system for analysis.

## Accessing Services

-   **Sample App**: [http://localhost:6500](http://localhost:6500)
-   **Kibana**: [http://localhost:5601](http://localhost:5601)
-   **Custom Dashboard**: [http://localhost:8501](http://localhost:8501)
-   **Elasticsearch**: [http://localhost:9200](http://localhost:9200)
