FROM debian:bullseye

# Update package lists and install required packages
RUN apt update --fix-missing && \
    apt install -y openjdk-17-jre ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# Copy the JAR file and entry point script
COPY target/FFmpeg-1.0-SNAPSHOT.jar app.jar
COPY GadiPianoSixAndHalfMinute.mp4 GadiPianoSixAndHalfMinute.mp4


# Set the entry point java
ENTRYPOINT ["java", "-jar", "app.jar"]