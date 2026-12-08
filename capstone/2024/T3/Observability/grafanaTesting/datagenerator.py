processRowUpdateimport datetime
import random
import time
import psycopg2
from psycopg2 import sql

def connect_to_db():
    return psycopg2.connect(
        dbname='tradeserver',
        user='myuser',
        password='REDACTED',
        host='192.168.1.114',
        port='5432'
    )

def send_events(conn, n):
    event_types = ["price-update", "client-holding-update", "market-value-update", "average-price-update", "average-holding-update", "workload-distribution", "cpu-usage", "memory-usage", "disk-usage"]
    # Define start of today
    today_start = datetime.datetime.combine(datetime.date.today(), datetime.time.min)

    with conn.cursor() as cur:
        for _ in range(n):
            event_type = random.choice(event_types)
            minutes_ahead = random.randint(1, 60)  # Random number of minutes into the future
            future_timestamp = today_start + datetime.timedelta(minutes=minutes_ahead)

            event = {
                "poolId": str(random.randint(100000, 900000)),
                "eventID": random.randint(1, 1000000000),
                "machineId": random.randint(1, 1000000000),
                "eventType": event_type,
                "eventKey": f"{event_type}-key",
                "eventValue": random.uniform(0, 100),  # Using uniform to allow decimal values
                "timestamp": future_timestamp.strftime("%Y-%m-%d %H:%M:%S")
            }
            insert_query = sql.SQL(
                "INSERT INTO events (poolId, eventID, machineId, eventType, eventKey, eventValue, timestamp) VALUES (%s, %s, %s, %s, %s, %s, %s)"
            )
            cur.execute(insert_query, list(event.values()))
            print(f"Inserted {event_type} event at {future_timestamp}: {event}")
        conn.commit()

def main():
    conn = connect_to_db()
    try:
        while True:
            num_events = random.randint(1, 1000)
            send_events(conn, num_events)
            # Random delay to simulate varying data entry times
            time.sleep(random.randint(1, 10))
    finally:
        conn.close()

if __name__ == "__main__":
    main()
