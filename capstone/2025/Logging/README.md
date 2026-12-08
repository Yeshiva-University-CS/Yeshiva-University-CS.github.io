# Distributed Container Logging System

This project implements a **distributed container log aggregation system**. It captures stdout and stderr from all containers running on each node and streams logs to a centralized Kafka topic. From there, logs are forwarded to both RabbitMQ (for real-time dashboards) and Elasticsearch (for persistent searchable storage).

---

## 🔧 Architecture Overview

```
+---------------------------+
|  Service Containers (any) |
+---------------------------+
            ▲
            | Docker API (attach)
            ▼
+---------------------------+
| docker_log_tap (per node) |
| Sends logs to local Kafka |
+---------------------------+
            |
            v
      Kafka (per node)
            |
   +--------+---------+
   |                  |
   v                  v
RabbitMQ         Elasticsearch
(log-stream)     (container-logs)
            |
            v
     Dashboard Connector
         (UI layer)
```

---

## 🗂 Directory Structure

```
logging/
├── docker-compose.yml               # Main Compose file for single node
├── services/
│   ├── docker_log_tap/              # Collects logs via Docker API → Kafka
│   ├── kafka_to_rabbitmq/           # Forwards Kafka logs → RabbitMQ
│   ├── kafka_to_elasticsearch/      # Forwards Kafka logs → Elasticsearch
│   └── dashboard_connector/         # Feeds RabbitMQ logs to dashboard
```

---

## 🚀 How to Run (Local Node)

1. Clone this repo:
   ```bash
   git clone <repo-url> logging && cd logging
   ```

2. Start everything:
   ```bash
   docker compose up --build
   ```

3. (Optional) Run a container to generate logs:
   ```bash
   docker run busybox echo "Hello from container"
   ```

Logs should appear in:
- `dashboard_connector` (live stream from RabbitMQ)
- Elasticsearch (at `http://localhost:9200/container-logs/_search`)

---

## 📦 Services Summary

| Service                  | Role                                        |
|--------------------------|---------------------------------------------|
| `docker_log_tap`         | Captures logs from all containers on node   |
| `kafka_to_rabbitmq`      | Sends logs to RabbitMQ for real-time UI     |
| `kafka_to_elasticsearch` | Writes logs to Elasticsearch for storage    |
| `dashboard_connector`    | Displays logs from RabbitMQ (UI component)  |

---

## ⚙️ Notes

- Each node runs its **own Kafka broker**, no cluster.
- All services communicate via `localhost` or Docker network aliases.
- One Compose file can be reused across nodes with hardcoded configs.

---

## 📄 License
MIT or similar — update this section for your project's actual license.
