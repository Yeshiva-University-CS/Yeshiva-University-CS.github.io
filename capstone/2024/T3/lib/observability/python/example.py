from kafka import KafkaProducer, KafkaConsumer
import time
from EventManager import EventManager
import random
import os
from dotenv import load_dotenv

load_dotenv()


print("Starting...")
producer = KafkaProducer(bootstrap_servers=os.getenv("KAFKA_URL"))
print("Connected")

event_manager = EventManager(producer, machineId=1)

pool_id = "PythonObservabilityDemo"

while True:
    event_manager.send_cpu_usage(pool_id)
    event_manager.send_memory_usage(pool_id)
    event_manager.send_event(pool_id, random.randint(0, 100000000), "testKey", random.randint(0, 100))
    time.sleep(1)

