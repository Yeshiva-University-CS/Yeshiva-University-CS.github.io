from fastapi import FastAPI, HTTPException
from pathlib import Path
import json
from models.configuration import Configuration

app = FastAPI()

@app.get("/getConfiguration")
def get_configuration():
    """
    Reads a configuration file from the hardcoded path './configuration.json'
    and returns it as a Configuration object.
    """
    config_file = Path("./configuration_service/configuration.json")
    print(f"Reading configuration from {config_file}")

    # Check if the file exists
    if not config_file.exists():
        raise HTTPException(status_code=404, detail="Configuration file not found")

    # Read the file content
    try:
        with config_file.open("r") as file:
            config_data = json.load(file)
            print(f"Configuration data: {config_data}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading configuration file: {str(e)}")

    # Parse the content into a Configuration object
    try:
        configuration = Configuration.from_dict(config_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error parsing configuration file: {str(e)}")

    # Return the configuration as a JSON response
    return configuration.to_json_dict()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=80)