# Start from the official MongoDB image
FROM mongo:latest

# Set environment variables for MongoDB (optional)
ENV MONGO_INITDB_ROOT_USERNAME=isigutt
ENV MONGO_INITDB_ROOT_PASSWORD=REDACTED


# Copy initialization scripts (if you have any)
COPY ./mongo-init /docker-entrypoint-initdb.d

# Make the seed script executable
RUN chmod +x /docker-entrypoint-initdb.d/seeddb.sh