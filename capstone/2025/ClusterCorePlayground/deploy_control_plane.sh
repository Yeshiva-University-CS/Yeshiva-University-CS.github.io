#!/bin/bash

# Define variables
PASSWORD="REDACTED"
REMOTE_PATH="/home/sack"
HOSTS=("cp1" "cp2" "cp3")
DOCKER_USERNAME="alinzer"
DOCKER_PASSWORD="REDACTED"

# Check if sshpass is installed
if ! command -v sshpass &> /dev/null; then
    echo "sshpass is not installed. Please install it first."
    echo "On Ubuntu/Debian: sudo apt-get install sshpass"
    echo "On macOS: brew install sshpass"
    exit 1
fi

# Function to deploy to a single host
deploy_to_host() {
    local host=$1
    local docker_compose_file="docker-compose-$host.yml"

    # Copy the docker-compose file
    echo "Copying docker-compose file to $host..."
    sshpass -p "$PASSWORD" scp "$docker_compose_file" "sack@$host:$REMOTE_PATH/docker-compose.yml"
    sshpass -p "$PASSWORD" scp haproxy.cfg "sack@$host:$REMOTE_PATH/"
    sshpass -p "$PASSWORD" scp -r "keepalived/$host" "sack@$host:$REMOTE_PATH/keepalived"

    if [ $? -ne 0 ]; then
        echo "Failed to copy file to $host"
        return 1
    fi

    # SSH into the host and run docker-compose
    echo "Running docker-compose on $host..."
    sshpass -p "$PASSWORD" ssh "sack@$host" "cd $REMOTE_PATH && \
        echo "$DOCKER_PASSWORD" | docker login -u "$DOCKER_USERNAME" --password-stdin && \
        docker compose down --volumes --remove-orphans && \
        docker compose up -d --build"

    if [ $? -ne 0 ]; then
        echo "Failed to run docker-compose on $host"
        return 1
    fi

    echo "Deployment to $host completed successfully!"
    return 0
}

# Main execution
echo "Starting deployment to control plane nodes..."

for host in "${HOSTS[@]}"; do
    deploy_to_host "$host"
    if [ $? -ne 0 ]; then
        echo "Deployment to $host failed. Continuing with next host..."
    fi
    echo "-----------------------------------"
done

echo "Deployment process completed!"
