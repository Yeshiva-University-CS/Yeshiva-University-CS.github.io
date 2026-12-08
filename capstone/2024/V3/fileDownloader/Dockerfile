# Use an official Maven runtime as a parent image
FROM maven:3.8.4-openjdk-17-slim AS build

# Set the working directory in the container
WORKDIR /app

# Copy the Maven project Object Model (POM) file to the container
COPY pom.xml .

# Optionally, resolve dependencies as a separate step to improve the build cache
RUN mvn dependency:resolve

RUN apt-get update && \
    apt-get install -y --no-install-recommends rabbitmq-server && \
    rm -rf /var/lib/apt/lists/*

# Copy the source code to the container
COPY src ./src


# Build the application
RUN mvn clean package

# Set the final base image
FROM openjdk:17-jdk-slim

# Set the working directory in the container
WORKDIR /app

# Copy the executable JAR file from the build stage to the new image
COPY --from=build /app/target/Interfaces-1.0-SNAPSHOT-jar-with-dependencies.jar app.jar

# Specify the command to run on container start
ENTRYPOINT ["java", "-jar", "app.jar"]