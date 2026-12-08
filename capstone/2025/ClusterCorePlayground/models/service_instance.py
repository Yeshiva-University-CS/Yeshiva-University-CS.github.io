from enum import Enum
from .service import Service

class Status(str, Enum):
    DEPLOY_REQUESTED = 'deploy_requested'
    DEPLOYED = 'deployed'
    DEPLOYMENT_FAILED = 'deployment_failed'
    START_REQUESTED = 'start_requested'
    STARTED = 'started'
    STOP_REQUESTED = 'stop_requested'
    STOPPED = 'stopped'

class ServiceInstance(Service):
    unique_id: str
    status: Status

    # Getter for unique_id.
    @property
    def get_unique_id(self) -> str:
        return self.unique_id

    # Getter for status.
    @property
    def get_status(self) -> Status:
        return self.status
    
    def get_service(self) -> str:
        return Service(
            service_name=self.get_service_name,
            image_url=self.get_image_url,
            number_of_replicas=self.get_number_of_replicas,
            requested_resources=self.get_requested_resources
        )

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
        "unique_id": "website.com-node2-1",
        "status": "started",
        "service_name": "website.com",
        "image_url": "//dkfkfngfngngfj",
        "number_of_replicas": 1,
        "requested_resources": {
            "cpu": 3,
            "ram": 10,
            "disk": 50
        }
    }

    # Create an instance of ServiceInstance from a dictionary.
    service = ServiceInstance.from_dict(sample_data)

    # Access the fields using the getter properties.
    print("Unique ID:", service.get_unique_id)
    print("Status:", service.get_status)
    print("Service Name:", service.get_service_name)
    print("Image URL:", service.get_image_url)
    print("Number of Replicas:", service.get_number_of_replicas)
    print("Requested Resources:", service.get_requested_resources)

    # Convert the instance back to a JSON dictionary.
    print("JSON Dictionary:", service.to_json_dict())
