from typing import Any, Dict, Optional, List

from models.resources import Resources
from models.service_instance import ServiceInstance, Status
from storage_interface.storage_service_wrapper import StorageService


class TestStorage(StorageService):
    """Test implementation of the StorageService interface using a dictionary."""

    def __init__(self, **kwargs):
        # No need to call super().__init__() as StorageService is an ABC without an __init__ method
        # Just initialize any instance variables we need
        self.host = kwargs.get('host', 'localhost')
        self.port = kwargs.get('port', 2379)

    def put(self, key: str, value: Any):
        print("put requested for key:", key, "value:", value)

    def get(self, key: str):
        print("get requested for key:", key)

    def delete(self, key: str):
        print("delete requested for key:", key)

    def get_prefix(self, prefix: str):
        """Get all keys with the given prefix."""
        print("get_prefix requested for prefix:", prefix)

    def delete_prefix(self, prefix: str):
        """Delete all keys with the given prefix."""
        print("delete_prefix requested for prefix:", prefix)

    def mark_node_dead(self, node_id: str):
        """Mark a node as dead."""
        print("mark_node_dead requested for node_id:", node_id)

    def get_service_instances_deployed_on_worker(self, worker_name: str):
        print("get_service_instances_deployed_on_worker requested for worker_name:", worker_name)

    def get_service_instances_for_service(self, service_name: str):
        print("get_service_instances_for_service requested for service_name:", service_name)

    def put_service_instances_for_service(self, service_instances: List[ServiceInstance]):
        print("put_service_instances_for_service requested for service_instances:", service_instances)

    def get_worker_ips(self) -> Dict[str, str]:
        """Get all worker IPs from the storage."""
        print("get_worker_ips requested")
        return {}

    def change_status(self, worker_name: str, service_key: str, new_status: Status, old_status: Status = None,
                      service_instance=None):
        print("change_status requested for worker_name:", worker_name, "service_key:", service_key,
              "new_status:", new_status, "old_status:", old_status, "service_instance:", service_instance)

    def register_worker(self, worker_name: str, specs: Resources, current_usage: Resources) -> None:
        print("register_worker requested for worker_name:", worker_name, "specs:", specs, "current_usage:", current_usage)