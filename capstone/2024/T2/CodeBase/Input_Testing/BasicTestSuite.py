import pandas as pd
import requests
import random
import uuid

# Global Variables
WEB_ADDRESS = 'http://127.0.0.1:5000/register'  # This should be changed as needed
data_collection = pd.DataFrame(columns=['clientID', 'startingBalance', 'txnID'])

class TestSuite:
    
    def create_register_request(self):
        client_id = random.randint(1000, 9999)  # Randomized client ID
        starting_balance = round(random.uniform(1000.00, 5000.00), 2)  # Randomized starting balance

        # Create request payload
        payload = {
            'clientID': client_id,
            'startingBalance': starting_balance
        }

        # Send HTTP request
        response = requests.post(WEB_ADDRESS, json=payload)
        response_data = response.json()

        # Add to pandas collection
        tx_id = response_data.get('txnID')  # Assuming the JSON response has a 'txnID' field
        global data_collection
        new_data = {'clientID': client_id, 'startingBalance': starting_balance, 'txnID': tx_id}
        data_collection = data_collection.append(new_data, ignore_index=True)
        print(new_data + "\n")

    def save_collection_to_csv(self, filename="data_collection.csv"):
        global data_collection
        data_collection.to_csv(filename, index=False)

    def merge_and_compare_csvs(self, csv_files, reference_csv):
        # Combine multiple CSV files
        combined_df = pd.concat([pd.read_csv(f) for f in csv_files], ignore_index=True)

        # Load the reference CSV file
        reference_df = pd.read_csv(reference_csv)

        # Combine all data for comparison
        all_data = pd.concat([combined_df, reference_df]).drop_duplicates(keep=False)

        # Identify the source of each non-duplicate row
        all_data['Source'] = all_data.apply(lambda row: 'Combined' if row in combined_df.values else 'Reference', axis=1)

        # Save the non-duplicates to a new CSV file
        all_data.to_csv('non_duplicates.csv', index=False)

# Usage Example
if __name__ == "__main__":
    test = TestSuite()
    [test.create_register_request() for _ in range(0,10)]
    test.save_collection_to_csv()
    #test.merge_and_compare_csvs(['file1.csv', 'file2.csv'], 'reference.csv')
