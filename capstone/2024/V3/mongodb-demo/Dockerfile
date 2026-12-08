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

EXPOSE 3001
# Copy the JAR file and entry point script
COPY target/mongodb-demo-0.0.1-SNAPSHOT.jar app.jar

# Copy the test file
#COPY 13secVideo.mp4 app/13secVideo.mp4
#COPY DraftDay.mp4 app/DraftDay.mp4
#COPY GadiTestVideo.mp4 app/GadiTestVideo.mp4

# Command to run the Java application
ENTRYPOINT ["java", "-jar", "app.jar"]