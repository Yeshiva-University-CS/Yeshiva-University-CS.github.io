#!/bin/sh
set -e

# Run the node manager with environment variables
# and pass any additional arguments provided to the container
python -m node_manager.node_manager \
  --worker-name "$WORKER_NAME" \
  --host "$HOST" \
  --port "$PORT" \
  --etcd-host "$ETCD_HOST" \
  --etcd-port "$ETCD_PORT" \
  "$@"
