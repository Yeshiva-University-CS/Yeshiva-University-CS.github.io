import asyncio
import json
import os
from aio_pika import connect_robust, Message, DeliveryMode
from aio_pika.abc import AbstractIncomingMessage
from http_client import HTTPClient
from logger import Logger

class RabbitMQConsumer:
    def __init__(self, queue_name="task_queue"):
        self.queue_name = queue_name
        self.http_client = HTTPClient()
        self.connection = None
        self.channel = None
        self.logger = Logger()

    async def initialize(self):
        self.logger.info("Initializing RabbitMQ connection")
        try:
            self.connection = await connect_robust(
                "amqp://guest:REDACTED@192.168.8.101:5672", reconnect_interval=5.0
            )
            self.channel = await self.connection.channel()
            await self.channel.set_qos(prefetch_count=1)
            self.logger.info("RabbitMQ connection established")
        except Exception as e:
            self.logger.error(f"Failed to initialize RabbitMQ connection: {e}")
            raise

    async def run(self):
        # Initialize connection and channel
        try:
            await self.initialize()

            async with self.connection:
                # Declare the queue
                queue = await self.channel.declare_queue(
                    self.queue_name,
                    durable=True,
                )

                self.logger.info(f"Waiting for messages on queue '{self.queue_name}'")
                await queue.consume(self.on_message)
                await asyncio.Future() 
        except Exception as e:
            self.logger.error(f"Error in RabbitMQ consumer: {e}")
            # Add reconnection logic if needed
            await asyncio.sleep(5)
            self.logger.info("Attempting to reconnect RabbitMQ consumer")
            await self.run()

    async def on_message(self, message: AbstractIncomingMessage):
        async with message.process():
            try:
                correlation_id = message.correlation_id
                reply_to = message.reply_to
                self.logger.info(f"Received message with correlation ID: {correlation_id}")
                self.logger.debug(f"Reply to: {reply_to}")

                message_body = json.loads(message.body)
                self.logger.debug(f"Message body: {message_body}")

                # Process the HTTP request
                self.logger.info("Processing HTTP request from message")
                response_data = await self.http_client.process_request(message_body)

                # Send the response back if reply_to queue exists
                if reply_to:
                    self.logger.info(f"Sending response back to {reply_to}")
                    await self._send_response(reply_to, correlation_id, response_data)
                else:
                    self.logger.warning("No reply_to queue specified, not sending a response")
            except Exception as e:
                self.logger.error(f"Error processing message: {e}", exc_info=True)

    async def _send_response(self, reply_to, correlation_id, response_data):
        self.logger.info(f"Sending response to {reply_to}")

        try:
            # Create a response message
            response_message = Message(
                body=json.dumps(response_data).encode(),
                correlation_id=correlation_id,
                delivery_mode=DeliveryMode.PERSISTENT
            )

            # Publish the response using the existing channel
            await self.channel.default_exchange.publish(
                response_message, routing_key=reply_to
            )
            self.logger.info(f"Response sent to {reply_to}")
        except Exception as e:
            self.logger.error(f"Failed to send response: {e}")
