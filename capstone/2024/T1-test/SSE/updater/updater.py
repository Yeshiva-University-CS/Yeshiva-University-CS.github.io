import socket
import json
import time
import sys

HOST = '127.0.0.1'
PORT = int(sys.argv[1]) + 2 # TODO - change this to env var
try:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))
        print(f"client connected to {HOST}:{PORT}")
        dataMessage = {
            'clientId': sys.argv[2],
            'ticker': 'AAPL',
            'quantity': 10,
            'price': 12.50,
            'marketValue': 10 * 12.50
        }
        serialized = json.dumps(dataMessage).encode()
        s.sendall(serialized)
        print(f"Sent with value of {dataMessage['quantity']}")
        operand = 7
        while True:
            operand = operand * -1
            dataMessage['quantity'] += operand
            dataMessage['marketValue'] = dataMessage['quantity'] * dataMessage['price']
            serialized = json.dumps(dataMessage).encode()
            s.sendall(serialized)   
            print(f"Sent with value of {dataMessage['quantity']}")
            time.sleep(1)
except ConnectionRefusedError:
    print("Connection refused")
