from kafka import KafkaProducer, KafkaConsumer
import time

print("Starting...")
producer = KafkaProducer(bootstrap_servers='localhost:9092')
print("Connected")
# Send three price updates
# "ABBV", "AACG", "A"

def send_price_updates():
    producer.send('PriceTopic', key=b'ABBV', value=b'{"ticker": "ABBV", "price": 100, "timestamp":1}')
    producer.send('PriceTopic', key=b'AACG', value=b'{"ticker": "AACG", "price": 200, "timestamp":2}')
    producer.send('PriceTopic', key=b'A', value=b'{"ticker": "A", "price": 300, "timestamp":3}')
    print("Sent price updates")


def send_port_updates():
    # Send three portfolio updates
    # Update to clienId: 1 holding "ABBV"
    producer.send('ClientHoldingsTopic', key=b'ABBV', value=b'{"clientId":1, "ticker": "ABBV", "quantity": 10, "last_updated": 4}')
    # Update to clienId: 2 holding "AACG"
    producer.send('ClientHoldingsTopic', key=b'AACG', value=b'{"clientId":2, "ticker": "AACG", "quantity": 20, "last_updated": 5}')
    # Update to clienId: 3 holding "A"
    producer.send('ClientHoldingsTopic', key=b'A', value=b'{"clientId":3, "ticker": "A", "quantity": 30, "last_updated": 6}')
    print("Sent holdings updates")


# Make sure all MVC updates are publishes
# ABBV price update -> change to clientId 1 and 3
# AACG -> clientId 1 and 2
# A -> client Id 1 and 3

def listen_for_mvc_updates():
    print("Connecting consumer")
    consumer = KafkaConsumer(bootstrap_servers='192.168.1.63:9092')
    consumer.subscribe(['MarketValueTopic'])
    print("Connected")
    for msg in consumer:
        print(msg)


send_port_updates()
# send_price_updates()
producer.flush(timeout=10)
print("Flushed")
while True:
    time.sleep(100)