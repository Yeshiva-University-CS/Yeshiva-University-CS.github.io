#!/bin/bash
# Fetch logs from all running koopdb pods and all containers.
# Each pod produces:
#   <pod>.log
#   <pod>.app.log
#   <pod>.infra.log

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "${SCRIPT_DIR}/config.sh"

OUTPUT_DIR="${SCRIPT_DIR}/k8-logs"
mkdir -p "${OUTPUT_DIR}"

echo "Retrieving running pods in namespace 'koopdb' on ${SERVER}..."

PODS=$(
sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} "${SERVER}" \
"doas k3s kubectl get pods \
-n koopdb \
--field-selector=status.phase=Running \
-o jsonpath='{.items[*].metadata.name}'"
)

if [ -z "${PODS}" ]; then
    echo "No running pods found."
    exit 0
fi

echo "Fetching logs..."

for POD in ${PODS}; do
    echo " -> ${POD}"

    RAW=$(
    sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} "${SERVER}" \
    "doas k3s kubectl logs \
    -n koopdb ${POD} \
    --all-containers=true \
    --tail=-1"
    )

    echo "${RAW}" > "${OUTPUT_DIR}/${POD}.log"

    echo "${RAW}" \
        | grep -Ei "com\.github\.koop|koop" \
        > "${OUTPUT_DIR}/${POD}.app.log" || true

    echo "${RAW}" \
        | grep -Ei "jetty|kafka|javalin|netty" \
        > "${OUTPUT_DIR}/${POD}.infra.log" || true
done

echo
echo "Log retrieval complete:"
echo " ${OUTPUT_DIR}/<pod>.log"
echo " ${OUTPUT_DIR}/<pod>.app.log"
echo " ${OUTPUT_DIR}/<pod>.infra.log"