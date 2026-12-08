from mock_kafka import MockKafkaProducer
from EventManager import EventManager
import time



kafkaProducer = MockKafkaProducer("output.txt")
event_manager = EventManager(kafkaProducer, "machine-1")

while True:
    event_manager.send_cpu_usage("test pool")
    time.sleep(1)


