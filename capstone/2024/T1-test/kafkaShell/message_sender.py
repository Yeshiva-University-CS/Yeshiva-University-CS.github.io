from kafka import KafkaProducer, KafkaConsumer
import time
import random

# Configuration
bootstrap_servers = ['localhost:9092']
topic_name = 'stock-updates'
stocks = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'FB']
update_interval = 2  # Interval in seconds between updates

# Create a Kafka producer
producer = KafkaProducer(bootstrap_servers=bootstrap_servers)

# Function to simulate sending stock updates
def send_stock_updates():
    while True:
        for stock in stocks:
            price = round(random.uniform(100, 500), 2)
            update_data = f"{stock}: {price}"
            producer.send(topic_name, update_data.encode('utf-8'))
            producer.flush()
            print(f"Sent: {update_data}")
        time.sleep(update_interval)

# Create a Kafka consumer
consumer = KafkaConsumer(topic_name, bootstrap_servers=bootstrap_servers, auto_offset_reset='latest', enable_auto_commit=False)

# Function to simulate receiving the latest update for each stock
def receive_latest_updates():
    latest_updates = {}
    for message in consumer:
        stock, price = message.value.decode('utf-8').split(': ')
        latest_updates[stock] = price
        print(f"\nReceived latest update: {stock}: {price}\n")
        if len(latest_updates) == len(stocks):
            break  # Break when we have an update for each stock

if __name__ == '__main__':
    try:
        # Start sending stock updates in the background
        from threading import Thread
        update_thread = Thread(target=send_stock_updates)
        update_thread.daemon = True
        update_thread.start()

        # Continuously receive and process the latest updates for each stock
        while True:
            receive_latest_updates()
            time.sleep(1)  # Simulate processing time for the latest updates

    except KeyboardInterrupt:
        print("Stopping...")
        producer.close()
        consumer.close()
