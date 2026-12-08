from kafka import KafkaProducer, KafkaConsumer
import time
from EventManager import EventManager
import random
import os
from dotenv import load_dotenv

import concurrent.futures

load_dotenv()


print("Starting...")
producer = KafkaProducer(bootstrap_servers=os.getenv("KAFKA_URL"))
print("Connected")

poolId = "mock-event-pool"

eventManagers =  [
    EventManager(producer, 1),
    EventManager(producer, 2),
    EventManager(producer, 3)
]

running = True

def send_cpu_usage_every_second(mgr: EventManager):
    while running:
        mgr.send_cpu_usage(poolId)
        mgr.send_memory_usage(poolId)
        time.sleep(1)

def send_start_end(mgr: EventManager):
    events = ["Price handler", "Holding handler"]
    while running:
        eventId = random.randint(0, 1000000000)
        evt = random.randint(0, 1)
        mgr.send_event(poolId, eventId, events[evt] + " start", time.time() * 1000)
        time.sleep(random.randint(100, 2000)/1000)
        mgr.send_event(poolId, eventId, events[evt] + " end", time.time() * 1000)
        time.sleep(.1)

def send_msgs_per_second(mgr: EventManager):
    while running:
        mgr.send_event(poolId, random.randint(0, 1000000000), "Price updates per second", random.randint(1000, 10000))
        mgr.send_event(poolId, random.randint(0, 1000000000), "Holding updates per second", random.randint(100, 1000))
        mgr.send_event(poolId, random.randint(0, 1000000000), "MVC updates per second", random.randint(500, 3000))
        time.sleep(1)


# Every second, send the CPU usage and memory of the each machine
# Constantly, send a start message, sleep for a random amoutn of time, send a stop message (either price update or holding update)
# Every second send a price updates per second and client holding updates per second
# and mvc updates per secon



def run_with_executor():
    global running
    with concurrent.futures.ThreadPoolExecutor() as executor:
        for mgr in eventManagers:
            executor.submit(send_cpu_usage_every_second, mgr)
            executor.submit(send_start_end, mgr)
            executor.submit(send_msgs_per_second, mgr)
        try:
            # this is to keep the main thread alive
            while True:
                time.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            running = False
            executor.shutdown()


run_with_executor()
