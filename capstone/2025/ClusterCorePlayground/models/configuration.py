from enum import Enum
from random import sample
from typing import List

from pydantic import BaseModel

class BackendStorage(str,Enum):
    ETCD = "etcd"
    ETCD_Mock = "etcd_mock"
class Service(str, Enum):
    ETCD = "etcd"
    CONFIG_SERVICE = "config_service"
    API_GATEWAY = "api_gateway"
    POD_MANAGER = "pod_manager"
    NODE_MANAGER = "node_manager"
    CP_HEARTBEAT = "cp_heartbeat"
    WORKER_HEARTBEAT = "worker_heartbeat"
    POD_MANAGER_MOCK = "pod_manager_mock"

class Machine(BaseModel):
    name: str
    ip: str

    # Getter for name
    @property
    def get_name(self) -> str:
        return self.name
    # Getter for ip
    @property
    def get_ip(self) -> str:
        return self.ip
    # Method to convert the object into a JSON-ready dictionary
    def to_json_dict(self) -> dict:
        return self.model_dump()
    # A class method that creates an instance from a dictionary
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)


# Define a model for the nested resource_usage dictionary.
class Configuration(BaseModel):
    control_plane_machine: Machine
    workers: List[Machine]
    backend_type: BackendStorage
    service_to_port: dict[str, int]


    # Getter for control_plane_machines
    @property
    def get_control_plane_machine(self) -> Machine:
        return self.control_plane_machine

    # Getter for workers
    @property
    def get_workers(self) -> List[Machine]:
        return self.workers
    # Getter for backend_type
    @property
    def get_backend_type(self) -> BackendStorage:
        return self.backend_type
    # Getter for service_to_port
    @property
    def get_service_to_port(self) -> dict[str, int]:
        return self.service_to_port
    # Method to convert the object into a JSON-ready dictionary
    def to_json_dict(self) -> dict:
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)



if __name__ == '__main__':
    #create a sample configuration
    machine_1={
        "name":"machine_1",
        "ip":  "132.204.32.1"
    }
    machine_2={
        "name":"machine_2",
        "ip": "124.54.245.23"
    }
    machine_3={
        "name":"machine_3",
        "ip": "203.193.53.9"
    }
    sample_configuration={
        "control_plane_machine": machine_1
        ,
        "workers": [
            machine_3
        ],
        "backend_type": "etcd",
        "service_to_port": {
            "etcd": 8080,
            "config_service": 8081
        }

    }
    # Create an instance of Configuration from a dictionary
    configuration = Configuration.from_dict(sample_configuration)
    # Access the fields using the getter properties
    print("Control Plane Machines:", configuration.get_control_plane_machines)
    print("Workers:", configuration.get_workers)
    print("Backend Type:", configuration.get_backend_type)
    # Convert the instance back to a JSON dictionary
    print("JSON Dictionary:", configuration.to_json_dict())
    # Create an instance of Machine from a dictionary
    machine = Machine.from_dict(machine_1)
    # Access the fields using the getter properties
    print("Machine Name:", machine.get_name)
    print("Machine IP:", machine.get_ip)
    # Convert the instance back to a JSON dictionary
    print("JSON Dictionary:", machine.to_json_dict())


