import logging
import json
import uuid
import asyncio
from fastapi import FastAPI, Request, HTTPException
from aio_pika import Message
from rabbitmq_client import setup_rabbitmq, response_futures

app = FastAPI()
rabbit_channel = None
callback_queue = None

@app.on_event("startup")
async def startup():
    global rabbit_channel, callback_queue
    _, rabbit_channel, callback_queue = await setup_rabbitmq()

    # Setup logging
    logging.basicConfig(level=logging.INFO)
    logging.info(f"Using callback queue: {callback_queue.name}")

    # Start consuming from the callback queue in the background
    async def consume_callback():
        async with callback_queue.iterator() as queue_iter:
            async for message in queue_iter:
                logging.info(f"Received message with correlation_id: {message.correlation_id}")
                await on_response(message)
                await message.ack()

    asyncio.create_task(consume_callback())

@app.post("/api/user/request/{service_name}")
async def user_request(service_name: str, request: Request):
    try:
        data = await request.json()
        data["service_name"] = service_name

        correlation_id = str(uuid.uuid4())
        future = asyncio.get_event_loop().create_future()
        response_futures[correlation_id] = future

        logging.info(f"Publishing to routing_key: {service_name}")
        logging.info(f"With reply_to: {callback_queue.name}")
        logging.info(f"With correlation_id: {correlation_id}")

        await rabbit_channel.default_exchange.publish(
            Message(
                body=json.dumps(data).encode(),
                correlation_id=correlation_id,
                reply_to=callback_queue.name
            ),
            routing_key=service_name
        )

        try:
            response = await asyncio.wait_for(future, timeout=10)
            return {"status": "success", "response": json.loads(response)}
        except asyncio.TimeoutError:
            response_futures.pop(correlation_id, None)
            raise HTTPException(status_code=504, detail="Timeout waiting for response")

    except Exception as e:
        logging.exception("Error while handling user request")
        return {"status": "error", "message": str(e)}

# You should define on_response somewhere globally accessible
async def on_response(message):
    future = response_futures.pop(message.correlation_id, None)
    if future:
        future.set_result(message.body.decode())
