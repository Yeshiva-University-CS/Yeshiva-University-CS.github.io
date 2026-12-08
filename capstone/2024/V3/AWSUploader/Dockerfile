FROM debian:bullseye

# Update package lists and install required packages
RUN apt update --fix-missing && \
    apt install -y openjdk-17-jre && \
    rm -rf /var/lib/apt/lists/*

# Copy the JAR file and entry point script
COPY target/AWSUploader-1.0-SNAPSHOT.jar app.jar
COPY 1secVideo.mp4 1secVideo.mp4


# Set the entry point java
ENTRYPOINT ["java", "-jar", "app.jar"]