import os
import json
class EventManager:
    def __init__(self, kafka_producer):
        self.producer = kafka_producer

    async def send_event(self, pool_id, msg):
        try:
            print("Attempting to publish message to Kafka", msg)
            await self.producer.send(
                topic=os.environ.get('OBSERVABILITY_EVENTS_TOPIC'),
                value=json.dumps({"poolId": pool_id, **msg}).encode('utf-8')
            )
            print("Sent message successfully")
        except Exception as e:
            print(f"Error publishing message: {e}")