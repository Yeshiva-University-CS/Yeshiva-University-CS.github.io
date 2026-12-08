#!/usr/bin/env python3

import pika
import time
import os
import json
import logging
import datetime
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/producer.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PutRabbitMq:
    def __init__(self, host='localhost'):
        """Initialize with RabbitMQ connection details"""
        self.host = host
        self.connection = None
        self.channel = None
        
        # Service IDs to rotate through
        self.service_ids = ["api-service-node1-1", "database-service-node1-1", "web-service-node2-1"]
        
        # Create logs directory
        os.makedirs("logs", exist_ok=True)
    
    def connect(self):
        """Connect to RabbitMQ"""
        # Connection parameters
        connection_params = pika.ConnectionParameters(
            host=self.host,
            connection_attempts=10,
            retry_delay=5
        )
        
        logger.info(f"Connecting to RabbitMQ at {self.host}...")
        
        try:
            # Connect to RabbitMQ
            self.connection = pika.BlockingConnection(connection_params)
            self.channel = self.connection.channel()
            return True
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            return False
    
    def setup_exchange(self):
        """Set up the headers exchange"""
        if not self.channel:
            if not self.connect():
                return False
        
        # Declare the headers exchange
        headers_exchange = 'headers_exchange'
        self.channel.exchange_declare(
            exchange=headers_exchange,
            exchange_type='headers'
        )
        
        logger.info(f"Declared headers exchange: {headers_exchange}")
        return True
    
    def run(self):
        """Run the RabbitMQ producer"""
        if not self.setup_exchange():
            logger.error("Failed to set up RabbitMQ exchange. Exiting.")
            return
        
        # Counter for messages and rounds
        counter = 0
        round_number = 1
        
        headers_exchange = 'headers_exchange'
        logger.info(f"Producer started. Publishing messages to headers exchange: {headers_exchange}")
        
        try:
            while True:
                # Rotate through service IDs
                service_id = self.service_ids[counter % len(self.service_ids)]
                counter += 1
                
                # Create timestamp and format it
                timestamp = time.time()
                formatted_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # Create message with service ID and round number
                message_text = f"Message for {service_id}"
                message_log = f"Sent: {message_text} at {formatted_time} with service_id={service_id}, round={round_number}"
                
                # Set up headers
                headers = {
                    'service_id': service_id,
                    'round': str(round_number)
                }
                
                # Publish message to the headers exchange
                self.channel.basic_publish(
                    exchange=headers_exchange,
                    routing_key='',  # Not used for headers exchanges
                    body=message_log,
                    properties=pika.BasicProperties(
                        delivery_mode=2,  # make message persistent
                        headers=headers
                    )
                )
                
                # Log the sent message
                logger.info(f"Sent: {message_text} at {formatted_time} with service_id={service_id}, round={round_number}")
                
                # If we've gone through all services, increment the round number
                if counter % len(self.service_ids) == 0:
                    round_number += 1
                
                # Wait 1 second before sending next message
                time.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Producer stopped by user")
            if self.connection:
                self.connection.close()
        except Exception as e:
            logger.error(f"Error in producer: {e}")
            if self.connection:
                self.connection.close()

if __name__ == "__main__":
    # Wait for RabbitMQ to be ready
    time.sleep(5)
    
    # Set RabbitMQ host from environment variable if provided
    rabbitmq_host = os.environ.get('RABBITMQ_HOST', 'localhost')
    
    # Start the RabbitMQ producer
    producer = PutRabbitMq(host=rabbitmq_host)
    producer.run()