import os
import json
import psutil
import random
import time 
import threading
from dotenv import load_dotenv

load_dotenv()

class EventManager:
    def __init__(self, kafka_producer, machineId=random.randint(0, 10000000000000)):
        self.producer = kafka_producer
        self.machineId = machineId

    def send_event(self, pool_id, event_id, event_key, event_value):
        try:
            full_msg = {
                "schema": {
                    "type": "struct",
                    "name": "event",
                    "fields": [
                        {
                            "field": "poolid",
                            "type": "string",
                        },
                        {
                            "field": "eventid",
                            "type": "int64",
                        },
                        {
                            "field": "machineid",
                            "type": "int64",
                        },
                        {
                            "field": "eventkey",
                            "type": "string",
                        },
                        {
                            "field": "eventvalue",
                            "type": "float",
                        },
                        {
                            "field": "timestamp",
                            "type": "int64",
                        },
                    ],
                },
                "payload": {
                    "poolid": pool_id,
                    "machineid": self.machineId,
                    "eventid": event_id,
                    "eventkey": event_key,
                    "eventvalue": event_value,
                    "timestamp": time.time() * 1000,
                },
            }
            print("Attempting to publish message to Kafka", full_msg)

            self.producer.send(
                topic=os.getenv('OBSERVABILITY_EVENTS_TOPIC'),
                value=json.dumps(full_msg).encode('utf-8')
            )
            print("Sent message successfully")
        except Exception as e:
            print(f"Error publishing message: {e}")


    def send_cpu_usage(self, pool_id):
        t = threading.Thread(target=self.send_cpu_off_thread, name="send_cpu", args=[pool_id])
        t.start()

    def send_cpu_off_thread(self, pool_id):
        event_value = psutil.cpu_percent(1)
        self.send_event(pool_id, random.randint(0, 10000000000000), "CPU_Usage", event_value)


    def send_memory_usage(self, pool_id):
        # gives a single float value
        self.send_event(pool_id,random.randint(0, 10000000000000), "Memory_Usage",psutil.virtual_memory().percent)


        
