# Archive note: Video-Streaming

This folder is an archived copy of the `main` branch of `S26-Distributed-Capstone/Video-Streaming`, commit `9643afaf6da7`, taken on 2026-12-08 for the Y.C. C.S. capstone archive.

Git history and other branches are not included. To make the copy suitable for publication:

- credentials (passwords, tokens, API keys, values in `.env` files) were replaced with `REDACTED`;
- personal email addresses were replaced with `removed@example.invalid`;
- build output, compiled files, videos and archives were left out (listed below).

The code will not run without restoring the removed configuration.

## Files with redactions

- `.env.example`
- `autoscaler/config.py`
- `autoscaler/tests/test_autoscaler_logic.py`
- `docs/installation.md`
- `k8s/rendered.yaml`
- `k8s/templates/autoscaler.yaml`
- `k8s/templates/minio.yaml`
- `k8s/templates/pgbouncer.yaml`
- `k8s/templates/postgres.yaml`
- `k8s/templates/processing-service.yaml`
- `k8s/templates/rabbitmq.yaml`
- `k8s/templates/status-service.yaml`
- `k8s/templates/streaming-service.yaml`
- `k8s/templates/upload-service.yaml`
- `k8s/values.yaml`
- `node-watcher/watcher.py`
- `processing-service/src/main/java/com/distributed26/videostreaming/processing/ProcessingServiceApplication.java`
- `scripts/mock_autoscaler.py`
- `shared/src/main/java/com/distributed26/videostreaming/shared/upload/RabbitMQBusConfig.java`
- `streaming-service/src/main/java/com/distributed26/videostreaming/streaming/service/StreamingServiceConfig.java`
- `upload-service/src/main/java/com/distributed26/videostreaming/upload/upload/UploadServiceApplication.java`
- `upload-service/src/main/java/com/distributed26/videostreaming/upload/upload/UploadStatusWebSocket.java`

## Left out

- `autoscaler/__pycache__/`: __pycache__ directory (generated or local tooling)
- `autoscaler/tests/__pycache__/`: __pycache__ directory (generated or local tooling)
