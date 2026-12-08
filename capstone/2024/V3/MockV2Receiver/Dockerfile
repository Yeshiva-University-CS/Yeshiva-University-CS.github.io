# Dockerfile

# Use a base image with Java installed
FROM debian:bullseye

# Install OpenJDK 17
RUN apt update --fix-missing && \
    apt install -y openjdk-17-jre ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# Install RabbitMQ
RUN apt-get update && \
    apt-get install -y --no-install-recommends rabbitmq-server && \
    rm -rf /var/lib/apt/lists/*

# Copy the JAR file and entry point script
COPY target/MockV2Receiver-1.0-SNAPSHOT.jar app.jar

# Command to run the Java application
ENTRYPOINT ["java", "-jar", "app.jar"]