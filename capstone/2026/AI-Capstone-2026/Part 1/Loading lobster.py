import pandas as pd
import os
import google.generativeai as genai

# Configure the Gemini API
# NOTE: In a production environment, use environment variables for keys.
api_key = "REDACTED"
genai.configure(api_key=api_key)

# Define the relative path to the dataset
# Get the directory where the script is located
script_dir = os.path.dirname(os.path.abspath(__file__))
# Construct the path relative to the script location
dataset_path = os.path.join(script_dir, '..', 'Datasets', 'LOBSTER_SampleFile_GOOG_2012-06-21_1', 'GOOG_2012-06-21_34200000_57600000_orderbook_1.csv')

# Note: The folder LOBSTER_SampleFile_... usually contains a CSV file inside. 
# Adjust the filename above if the CSV name differs within that folder.
# If the path provided is the file itself, remove the extra join.

try:
    # Load the dataset
    # LOBSTER data typically has no header row.
    # For Level 1 orderbook, the columns are: Ask Price 1, Ask Size 1, Bid Price 1, Bid Size 1
    column_names = ['Ask Price 1', 'Ask Size 1', 'Bid Price 1', 'Bid Size 1']
    df = pd.read_csv(dataset_path, header=None, names=column_names)
    
    # Print the first few lines
    print(df.head())

    # --- Send to Gemini ---
    try:
        # Prepare the prompt with the data
        # We'll convert the first 10 rows to a string representation
        data_snippet = df.head(10).to_string()
        
        prompt = f"""
        I have some Level 1 LOBSTER orderbook data for GOOG. 
        The columns are Ask Price 1, Ask Size 1, Bid Price 1, Bid Size 1.
        Optionally, there might be execution data, but here is the snapshot of the orderbook.
        Note that prices are multiplied by 10,000 (e.g. 5802300 means $580.23).
        
        Here are the first 10 rows:
        {data_snippet}
        
        Based on this limited snapshot (just the top of the book for a few ticks), does it look like there is more selling pressure or buying pressure? Is it a good time to buy immediately?
        """

        print("\nConnecting to Gemini...")
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        
        print("\nGemini Response:")
        print(response.text)

    except Exception as gemini_error:
        print(f"Error calling Gemini: {gemini_error}")

except FileNotFoundError:
    print(f"File not found at: {os.path.abspath(dataset_path)}")
except Exception as e:
    print(f"An error occurred: {e}")