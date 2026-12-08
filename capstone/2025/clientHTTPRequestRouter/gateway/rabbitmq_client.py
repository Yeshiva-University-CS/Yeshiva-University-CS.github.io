# rabbitmq_client.py
import asyncio
import aio_pika
from aio_pika import Message, IncomingMessage
import uuid

response_futures = {}

async def on_message(message: IncomingMessage):
    correlation_id = message.correlation_id
    if correlation_id and correlation_id in response_futures:
        future = response_futures.pop(correlation_id)
        future.set_result(message.body.decode())

async def setup_rabbitmq():
    connection = await aio_pika.connect_robust("amqp://guest:REDACTED@rabbitmq/")
    channel = await connection.channel()
    #callback_queue = await channel.declare_queue(exclusive=True)
    callback_queue = await channel.declare_queue(
        name="gateway_callback_queue",  # You can change this to any unique name
        durable=False,
        exclusive=True,
        auto_delete=True
    )
    await callback_queue.consume(on_message)
    return connection, channel, callback_queue

