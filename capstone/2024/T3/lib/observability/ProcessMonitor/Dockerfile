# Use a base image with Java pre-installed
FROM eclipse-temurin:17

# Set the working directory in the container
WORKDIR /app

RUN pwd
# Copy the JAR file into the container at /app
COPY target/observe-1.0-SNAPSHOT.jar /app/observe-1.0-SNAPSHOT.jar
COPY target/lib /app/lib

# Command to run the application when the container starts
CMD ["java", "-jar", "observe-1.0-SNAPSHOT.jar"]