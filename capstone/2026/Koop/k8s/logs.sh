#!/bin/bash
# Tail logs for a koopdb pod, with optional log-category filtering.
#
# Usage:
#   bash k8s/logs.sh <pod-name> [options]
#
# Options:
#   -f              Follow (stream) the log
#   --tail N        Number of lines to show (default: 200)
#   --app           Show only application logs (com.github.koop.*)
#   --infra         Show only infrastructure logs (Jetty, Kafka, Javalin, Netty)
#   --jetty         Show only Jetty logs
#   --kafka         Show only Kafka logs
#
# Examples:
#   bash k8s/logs.sh query-processor-abc123 --app
#   bash k8s/logs.sh query-processor-abc123 --app -f
#   bash k8s/logs.sh query-processor-abc123 --infra --tail 500
#   bash k8s/logs.sh storage-node-set1-0 --jetty
#
# How filtering works:
#   log4j2 embeds the abbreviated logger name (package) in every line via %logger{36}.
#   Application loggers contain "koop"; framework loggers contain "jetty", "kafka", etc.
#   Because Jetty/Kafka are suppressed to WARN in log4j2.xml, --infra only shows
#   warnings and errors from those libraries — not their normal chatter.
#   To see DEBUG app logs, set LOG_LEVEL=DEBUG in the deployment env.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "${SCRIPT_DIR}/config.sh"

POD="${1:?usage: logs.sh <pod-name> [--app|--infra|--jetty|--kafka] [--tail N] [-f]}"
shift

FOLLOW=false
TAIL=200
FILTER=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        -f)           FOLLOW=true ;;
        --tail)       TAIL="$2"; shift ;;
        --app)        FILTER="app" ;;
        --infra)      FILTER="infra" ;;
        --jetty)      FILTER="jetty" ;;
        --kafka)      FILTER="kafka" ;;
        *)            echo "Unknown option: $1"; exit 1 ;;
    esac
    shift
done

# Build the grep pipe based on the requested filter.
# The logger name column in the pattern "%logger{36}" always contains the
# abbreviated package, so these patterns reliably distinguish app vs. framework.
case "$FILTER" in
    app)   GREP_CMD='grep "koop"' ;;
    infra) GREP_CMD='grep -E "jetty|kafka|javalin|netty"' ;;
    jetty) GREP_CMD='grep "jetty"' ;;
    kafka) GREP_CMD='grep "kafka"' ;;
    *)     GREP_CMD='cat' ;;
esac

if [ "$FOLLOW" = true ]; then
    sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} -t "${SERVER}" \
        "doas k3s kubectl logs -n koopdb ${POD} -f | ${GREP_CMD}"
else
    sshpass -p "${SSH_PASS}" ssh ${SSH_OPTS} "${SERVER}" \
        "echo '=== logs (tail ${TAIL}) ==='; \
         doas k3s kubectl logs -n koopdb ${POD} --tail=${TAIL} | ${GREP_CMD}; \
         echo; echo '=== describe (last 40 lines) ==='; \
         doas k3s kubectl describe pod -n koopdb ${POD} | tail -40"
fi
