# Define the main JobDeployed model.
from pydantic import BaseModel

from models.resources import Resources


class JobDeployed(BaseModel):
    job_id: str
    image_url: str
    number_of_replicas: int
    expected_usage: Resources

    # Getter for job_id.
    @property
    def get_job_id(self) -> str:
        return self.job_id
    
    # Getter for image_url.
    @property
    def get_image_url(self) -> str:
        return self.image_url

    # Getter for number_of_replicas.
    @property
    def get_number_of_replicas(self) -> int:
        return self.number_of_replicas

    # Getter for expected_usage.
    @property
    def get_expected_usage(self) -> Resources:
        return self.expected_usage

    # Method to convert the object into a JSON-ready dictionary.
    def to_json_dict(self) -> dict:
        return self.model_dump()

    # A class method that creates an instance from a dictionary.
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)


# Example usage
if __name__ == '__main__':
    sample_data = {
        "job_id": "12345",
        "image_url": "//dkfkfngfngngfj",
        "number_of_replicas": 8,
        "expected_usage": {
            "cpu": 3,
            "ram": 10,
            "disk": 50
        }
    }

    # Create an instance of JobDeployed from a dictionary.
    job = JobDeployed.from_dict(sample_data)

    # Access the fields using the getter properties.
    print("Job ID:", job.get_job_id)
    print("Image URL:", job.get_image_url)
    print("Number of Replicas:", job.get_number_of_replicas)
    print("Expected Usage:", job.get_expected_usage)

    # Convert the instance back to a JSON dictionary.
    print("JSON Dictionary:", job.to_json_dict())
