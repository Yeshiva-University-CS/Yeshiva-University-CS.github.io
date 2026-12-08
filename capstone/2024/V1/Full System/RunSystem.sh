#!/bin/bash

mvn clean package -DskipTests

if [ $? -ne 0 ]; then
    echo "Build failed"
    exit 1
fi

docker compose up --detach --build --wait
