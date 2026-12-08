# Start with a base image containing Java runtime
FROM eclipse-temurin:17

# Set the working directory in the container
WORKDIR /app

# The application's jar file
ARG JAR_FILE=target/StorageNode.jar

# Copy the application's jar to the container
COPY ${JAR_FILE} app.jar

# Copy the project dependencies
COPY target/lib /app/lib

# Run the jar file
ENTRYPOINT ["java","-jar","app.jar"]
