import aio_pika

response_futures = {}


async def on_message(message: aio_pika.abc.AbstractIncomingMessage):
    async with message.process():
        print(f"Received message: {message.body.decode()}")
        correlation_id = message.correlation_id
        if correlation_id and correlation_id in response_futures:
            future = response_futures.pop(correlation_id)
            future.set_result(message.body.decode())
            print(f"Message body: {message.body.decode()}")
            print(f"Future set for correlation_id: {correlation_id}")
        else:
            print(f"No future found for correlation_id: {correlation_id}")
            print(f"Message without correlation_id: {message.body.decode()}")
