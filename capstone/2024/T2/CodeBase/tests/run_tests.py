import os
import requests
import pandas as pd
from pymongo import MongoClient
import time

base_url = "http://127.0.0.1:5000"  # assuming local deployment
mongo_url = "mongodb://isigutt:REDACTED@localhost:27017/"  # assuming default MongoDB installation

def execute_tests_from_csv(file_path):
    data = pd.read_csv(file_path)
    txn_list = list()
    for index, row in data.iterrows():
        payload = row.to_dict()
        returned = payload.pop('pass_fail_na', None)
        method = payload.pop('method', None)
        returned_txn_id = None
        if method == 'buy':
            returned_txn_id = test_buy(payload)
        elif method == 'sell':
            returned_txn_id = test_sell(payload)
        elif method == 'register':
            test_register(payload)  # Assuming registration does not return a txnID
        # add tx if it was supposed to pass
        if returned == "pass":
            txn_list.append(returned_txn_id)
    return txn_list


def test_buy(payload):
    try:
        url = f"{base_url}/buy"
        response = requests.post(url, json=payload)
        response_data = response.json()
        return response_data.get('txnID')  # Assuming JSON response contains 'txnID'
    except requests.exceptions.RequestException as e:
        print(f"Error submitting buy request: {e}")
        return None

def test_sell(payload):
    try:
        url = f"{base_url}/sell"
        response = requests.post(url, json=payload)
        response_data = response.json()
        return response_data.get('txnID')  # Assuming JSON response contains 'txnID'
    except requests.exceptions.RequestException as e:
        print(f"Error submitting sell request: {e}")
        return None

def test_register(payload):
    try:
        url = f"{base_url}/register"
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            print("Register Successful:", response.json())
        elif response.status_code == 500:
            print("Server Error: Received status code 500")
        else:
            print(f"Unexpected status code received: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"Error submitting register request: {e}")

def get_all_transactions():
    client = MongoClient(mongo_url)
    try:
        db = client['QueryDB']
        transactions_collection = db['transactions']
        transactions_list = list()
        for transaction in transactions_collection.find({}):
            transactions_list.append(transaction.get('txnID'))
        
        return transactions_list
        # return {txn['txnID']: txn for txn in transactions_collection.find({})}
    finally:
        client.close()

def execute_checks_from_csv(output_file, txn_list, mongo_transactions):
    try:
        data = pd.read_csv(output_file)
        if 'txnID' not in data.columns:
            print("CSV file does not contain 'txnID' column.")
            return ['CSV file format error']
        errors = []
        for index, row in data.iterrows():
            input_txn_id = row['txnID']
            if input_txn_id in txn_list:
                mongo_txn_id = txn_list[input_txn_id]
                if mongo_txn_id not in mongo_transactions:
                    errors.append(input_txn_id)
            else:
                errors.append(input_txn_id)
        return errors
    except Exception as e:
        print(f"An error occurred: {e}")
        return ['Error processing the file']


def run_test():
    folder = "tests/BigBoyTest"
    input_file = os.path.join(folder, "BigBoyTest.csv")
    # output_file = os.path.join(folder, "output.csv")

    txn_list = execute_tests_from_csv(input_file)
    time.sleep(2)
    mongo_transactions = get_all_transactions()
    # not_in_transactions = execute_checks_from_csv(output_file, txn_list, mongo_transactions)

    failures = 0
    for txn in txn_list:
        if not txn in mongo_transactions:
            print(f"Error with txn {txn}")
            failures += 1

    print(f"{failures} out of {len(txn_list)} failed")

if __name__ == "__main__":
    # test_folders = [f for f in os.listdir('tests') if os.path.isdir(os.path.join('tests', f))]
    # for folder in test_folders:
    #     # folder = "basic_2_reg_and_buy_and_sell"
    #     print(f"Running test: {folder}")
    #     run_test(folder)

    run_test()
