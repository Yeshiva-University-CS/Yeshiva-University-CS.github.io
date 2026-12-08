#!/bin/bash
mvn clean install
#cp ./tcp-proxy/target/tcp-proxy-1.0-jar-with-dependencies.jar echo-server/target
docker-compose build
docker-compose up