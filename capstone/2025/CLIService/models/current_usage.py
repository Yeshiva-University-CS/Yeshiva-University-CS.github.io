from pydantic import BaseModel
from models.resources import Resources

class CurrentUsage(BaseModel):
    current_usage: Resources

    # Getter for current_usage
    @property
    def get_current_usage(self) -> Resources:
        return self.current_usage

    # Method to convert the object into a JSON-ready dictionary
    def to_json_dict(self) -> dict:
        return self.model_dump()

    # A class method that creates an instance from a dictionary
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)

# Example usage
if __name__ == '__main__':
    sample_data = {
        "current_usage": {
            "cpu": 2,
            "ram": 8,
            "disk": 100
        }
    }

    # Create an instance of CurrentUsage from a dictionary
    current_usage = CurrentUsage.from_dict(sample_data)

    # Access the field using the getter property
    print("Current Usage:", current_usage.get_current_usage)

    # Convert the instance back to a JSON dictionary
    print("JSON Dictionary:", current_usage.to_json_dict())