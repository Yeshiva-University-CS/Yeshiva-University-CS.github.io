from pydantic import BaseModel

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .container_metrics import Cresources


# Define a model for the nested resource_usage dictionary.
class Cresources(BaseModel):
    cpu: float
    ram: float
    disk: float

    @property
    def get_cpu(self) -> float:
        return self.cpu

    @property
    def get_ram(self) -> float:
        return self.ram

    @property
    def get_disk(self) -> float:
        return self.disk

    def to_json_dict(self) -> dict:
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)
    
    @classmethod
    def from_two_resources(cls, total: 'Cresources', used: 'Cresources'):
        """
        Create an Resources instance by subtracting the 'used' specs from the 'total' specs.
        Meant to represent an available resources object.
        """
        available = cls(
            cpu=total.get_cpu - used.get_cpu,
            ram=total.get_ram - used.get_ram,
            disk=total.get_disk - used.get_disk
        )
        return available
    
    @classmethod
    def weighted_sum(cls, r1, r2, alpha: float) -> "Cresources":
        return cls(
            cpu=float(alpha * r1.cpu + (1 - alpha) * r2.cpu),
            ram=float(alpha * r1.ram + (1 - alpha) * r2.ram),
            disk=float(alpha * r1.disk + (1 - alpha) * r2.disk)
        )

if __name__ == '__main__':
    sample_data = {
        "cpu": 3.0,
        "ram": 10.0,
        "disk": 50.0
    }

    resources = Cresources.from_dict(sample_data)
    print("CPU:", resources.get_cpu)
    print("RAM:", resources.get_ram)
    print("Disk:", resources.get_disk)
    print("JSON Dictionary:", resources.to_json_dict())
