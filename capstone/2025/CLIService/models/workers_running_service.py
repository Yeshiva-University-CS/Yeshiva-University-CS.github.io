from pydantic import BaseModel
from typing import List

class WorkersRunningService(BaseModel):
    worker_list: List[str]

    # Getter for worker_list
    @property
    def get_worker_list(self) -> List[str]:
        return self.worker_list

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
        "worker_list": ["worker1", "worker2", "worker3"]
    }

    # Create an instance of WorkersRunningService from a dictionary
    workers_running_service = WorkersRunningService.from_dict(sample_data)

    # Access the field using the getter property
    print("Worker List:", workers_running_service.get_worker_list)

    # Convert the instance back to a JSON dictionary
    print("JSON Dictionary:", workers_running_service.to_json_dict())