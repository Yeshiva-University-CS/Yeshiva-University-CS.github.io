#!/bin/bash
# Fetch logs from all running koopdb pods and save them to a local directory.
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "${SCRIPT_DIR}/config.sh"

# Create the k8-logs output directory
OUTPUT_DIR="${SCRIPT_DIR}/k8-logs"
mkdir -p "${OUTPUT_DIR}"

echo "Retrieving list of running pods in namespace 'koopdb' on server ${SERVER}..."

# Retrieve all running pods using the existing SSH credentials
PODS=$(sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} "${SERVER}" \
    "doas k3s kubectl get pods -n koopdb --field-selector=status.phase=Running -o custom-columns=:metadata.name --no-headers")

if [ -z "${PODS}" ]; then
    echo "No running pods found."
    exit 0
fi

echo "Fetching logs into ${OUTPUT_DIR}/ ..."

# Iterate over each pod and dump its logs to a file
for POD in ${PODS}; do
    # Sanitize pod name string
    POD=$(echo "${POD}" | xargs)
    if [ -n "${POD}" ]; then
        echo " -> Downloading logs for ${POD}..."
        sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} "${SERVER}" \
            "doas k3s kubectl logs -n koopdb ${POD}" > "${OUTPUT_DIR}/${POD}.log"
    fi
done

echo "Log retrieval complete. Files are located in ${OUTPUT_DIR}/"