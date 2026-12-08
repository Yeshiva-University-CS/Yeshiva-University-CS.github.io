# Use an official Maven runtime as a parent image
FROM maven:3.8.4-openjdk-17-slim AS build

# Set the working directory in the container
WORKDIR /app

# Copy the Maven project Object Model (POM) file to the container
COPY pom.xml .

# Copy the source code to the container
COPY src ./src

# Build the application
RUN mvn clean package

# Set the final base image
FROM openjdk:17-jdk-slim

# Set the working directory in the container
WORKDIR /app

# Copy the executable JAR file from the build stage to the new image
COPY --from=build /app/target/Java_Saga_Node-1.0-SNAPSHOT.jar .

# Specify the command to run on container start
CMD ["java", "-jar", "Java_Saga_Node-1.0-SNAPSHOT.jar"]

