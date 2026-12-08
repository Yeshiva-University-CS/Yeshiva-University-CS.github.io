#!/bin/bash

# Define variables
PASSWORD="REDACTED"
DOCKER_COMPOSE_FILE="docker-compose-worker.yml"
REMOTE_PATH="/home/sack"
HOSTS=("node1" "node2" "node3")
DOCKER_USERNAME="alinzer"
DOCKER_PASSWORD="REDACTED"
# HOSTS=("node1" "node2" "node3" "node4" "node5" "node6" "node7" "node8" "node9" "node10" "node11" "node12")

# Check if sshpass is installed
if ! command -v sshpass &> /dev/null; then
    echo "sshpass is not installed. Please install it first."
    echo "On Ubuntu/Debian: sudo apt-get install sshpass"
    echo "On macOS: brew install hudochenkov/sshpass/sshpass"
    exit 1
fi

# Function to deploy to a single host
deploy_to_host() {
    local host=$1

    # Copy the docker-compose file
    echo "Copying docker-compose file to $host..."
    sshpass -p "$PASSWORD" scp "$DOCKER_COMPOSE_FILE" "sack@$host:$REMOTE_PATH/"

    if [ $? -ne 0 ]; then
        echo "Failed to copy file to $host"
        return 1
    fi

    # # Create mock_pm directory if it doesn't exist
    # echo "Creating mock_pm directory on $host..."
    # sshpass -p "$PASSWORD" ssh "sack@$host" "mkdir -p $REMOTE_PATH/mock_pm"

    # # Copy the mock_pm files
    # echo "Copying mock_pm files to $host..."
    # sshpass -p "$PASSWORD" scp -r mock_pm/* "sack@$host:$REMOTE_PATH/mock_pm/"

    # if [ $? -ne 0 ]; then
    #     echo "Failed to copy mock_pm files to $host"
    #     return 1
    # fi

    # # Create necessary directories for volumes
    # echo "Creating necessary directories for volumes on $host..."
    # sshpass -p "$PASSWORD" ssh "sack@$host" "mkdir -p $REMOTE_PATH/node_manager_data $REMOTE_PATH/db"

    # No need to create Docker socket directory since we're not using it

    echo "Running docker-compose on $host..."
    sshpass -p "$PASSWORD" ssh "sack@$host" \
        "cd $REMOTE_PATH && \
        echo "$DOCKER_PASSWORD" | docker login -u "$DOCKER_USERNAME" --password-stdin && \
        WorkerName=$host docker compose -f $DOCKER_COMPOSE_FILE down && \
        docker system prune -a --volumes -f && \
        WorkerName=$host docker compose -f $DOCKER_COMPOSE_FILE up -d --build"

    if [ $? -ne 0 ]; then
        echo "Failed to run docker-compose on $host"
        return 1
    fi

    echo "Deployment to $host completed successfully!"
    return 0
}

# Main execution
echo "Starting deployment to worker nodes..."

for host in "${HOSTS[@]}"; do
    deploy_to_host "$host"
    if [ $? -ne 0 ]; then
        echo "Deployment to $host failed. Continuing with next host..."
    fi
    echo "-----------------------------------"
done

echo "Deployment process completed!"
