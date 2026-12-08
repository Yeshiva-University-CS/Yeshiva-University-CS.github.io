# Use the official MongoDB image from Docker Hub
FROM mongo:latest

ADD sink_connector /tutorials/sink_connector
ADD utils /usr/local/bin
RUN chmod +x /usr/local/bin/cx
RUN chmod +x /usr/local/bin/del
RUN chmod +x /usr/local/bin/kc
RUN chmod +x /usr/local/bin/status

RUN apt-get -y update
RUN apt-get -y upgrade
RUN apt-get install -y --no-install-recommends apt-utils
RUN apt-get install -y curl
RUN apt-get install -y dos2unix
RUN apt-get install -y kafkacat


RUN dos2unix /usr/local/bin/*



# ENV MONGO_INITDB_DATABASE=TradeServer

# Set the working directory in the container
WORKDIR /usr/src/configs

# Copy the seed script into the Docker image
COPY seed.sh .

# Copy the CSV data into the Docker image
RUN mkdir ./data
COPY priceTableSeed.csv ./data/priceTableSeed.csv

# Make the seed script executable
RUN chmod +x seed.sh

# Expose ports (default MongoDB port is 27017)
# EXPOSE 27017


# Run the seed script when the container starts
# CMD ["./seed.sh"]
