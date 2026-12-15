import os
import google.generativeai as genai
# import google.genai as genai

# Configure the API key
# Best practice: set GOOGLE_API_KEY in your environment variables.
# Alternatively, replace os.environ.get("GOOGLE_API_KEY") with "YOUR_ACTUAL_API_KEY"
api_key = "REDACTED" #bad practice but wtvr

if not api_key:
    print("Error: API Key not found.")
    print("Please set the GOOGLE_API_KEY environment variable or replace the variable in the script with your key.")
else:
    try:
        genai.configure(api_key=api_key)

        # Initialize the model (using gemini-1.5-flash as it's often the versatile default, or gemini-pro)
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Generate content
        response = model.generate_content("Write a discription of our team. We are the claude team writint out university capstone project. We specialize in AI and our team has Charles Lando, Manny Nagel and Zachary Mankowitz. Our project has to do with using AI to better sell stocks by using agents. Make it nice and fun!")
        
        print("Response from Gemini:")
        print(response.text)
    except Exception as e:
        print(f"An error occurred: {e}")
