from typing import Dict, List, Optional
import time
from enum import Enum
from pydantic import BaseModel

from .resources import Resources
from .service_instance import Status
from .service_metric import ServiceMetricV2

class NodeStatus(Enum):
    HEALTHY = 'HEALTHY'
    DISCONNECTED = 'DISCONNECTED'

class NodeMetricV2(BaseModel):
    """Node metric that tracks resources and services on a node"""
    node_id: str
    status: NodeStatus
    total_specs: Resources
    resource_usage: Resources
    heartbeat_timestamp: int  # Unix timestamp (milliseconds)
    # Changed from List to Dict with unique_id as key
    services: Dict[str, ServiceMetricV2] = {}
    
    @property
    def get_node_id(self) -> str:
        return self.node_id
    
    @property
    def get_status(self) -> NodeStatus:
        return self.status
    
    @property
    def get_specs(self) -> Resources:
        return self.total_specs
    
    @property
    def get_total_specs(self) -> Resources:
        return self.total_specs
    
    @property
    def get_resource_usage(self) -> Resources:
        return self.resource_usage
    
    @property
    def get_heartbeat_timestamp(self) -> int:
        return self.heartbeat_timestamp
    
    @property
    def get_services(self) -> Dict[str, ServiceMetricV2]:
        return self.services
    
    def cpu_usage_percent(self) -> float:
        """Calculate CPU usage as percentage of total capacity"""
        capacity = self.total_specs.get_cpu
        usage = self.resource_usage.get_cpu
        return (usage / capacity * 100) if capacity > 0 else 0
    
    def ram_usage_percent(self) -> float:
        """Calculate RAM usage as percentage of total capacity"""
        capacity = self.total_specs.get_ram
        usage = self.resource_usage.get_ram
        return (usage / capacity * 100) if capacity > 0 else 0
    
    def disk_usage_percent(self) -> float:
        """Calculate disk usage as percentage of total capacity"""
        capacity = self.total_specs.get_disk
        usage = self.resource_usage.get_disk
        return (usage / capacity * 100) if capacity > 0 else 0
    
    def add_service(self, service: ServiceMetricV2):
        """Add a service to this node"""
        self.services[service.unique_id] = service
    
    def get_service(self, service_id: str) -> Optional[ServiceMetricV2]:
        """Get a service by ID"""
        return self.services.get(service_id)
    
    def remove_service(self, service_id: str):
        """Remove a service from this node"""
        if service_id in self.services:
            del self.services[service_id]
    
    def update_heartbeat(self):
        """Update the heartbeat timestamp to current time"""
        self.heartbeat_timestamp = int(time.time() * 1000)
    
    def get_stopped_service_ids(self) -> set[str]:
        """
        Get a list of service IDs that have a status of 'STOPPED'
        
        Returns:
            List[str]: List of service IDs with STOPPED status
        """
        stopped_services = set()
        for service_id, service in self.services.items():
            if service.status == Status.STOPPED:
                stopped_services.add(service_id)
        return stopped_services
    
    def to_json_dict(self) -> dict:
        """Convert to JSON dictionary"""
        return {
            "node_id": self.node_id,
            "status": self.status.value,
            "specs": self.total_specs.to_json_dict(),
            "resource_usage": self.resource_usage.to_json_dict(),
            "heartbeat_timestamp": self.heartbeat_timestamp,
            "cpu_usage_percent": self.cpu_usage_percent(),
            "ram_usage_percent": self.ram_usage_percent(),
            "disk_usage_percent": self.disk_usage_percent(),
            "services": {service_id: service.to_json_dict() for service_id, service in self.services.items()}
        }
    
    def print_details(self):
        """Print detailed information about the node"""
        print(f"=== Node: {self.node_id} ===")
        print(f"Status: {self.status.value}")
        print(f"Resource Utilization:")
        print(f"  CPU: {self.resource_usage.get_cpu} / {self.total_specs.get_cpu} ({self.cpu_usage_percent():.1f}%)")
        print(f"  RAM: {self.resource_usage.get_ram} / {self.total_specs.get_ram} ({self.ram_usage_percent():.1f}%)")
        print(f"  Disk: {self.resource_usage.get_disk} / {self.total_specs.get_disk} ({self.disk_usage_percent():.1f}%)")
        print(f"Last Heartbeat: {self.heartbeat_timestamp}")
        
        # Print service summary
        print(f"Services ({len(self.services)}):")
        for service_id, service in self.services.items():
            print(f"  {service_id}: {service.status.value}, "
                f"CPU: {service.cpu_usage_percent():.1f}%, RAM: {service.ram_usage_percent():.1f}%")
        
    @classmethod
    def from_dict(cls, data: dict):
        """Create instance from dictionary"""
        # Copy the data to avoid modifying the original
        node_data = data.copy()
        
        # Convert nested dictionaries to their proper objects
        if "specs" in node_data and isinstance(node_data["specs"], dict):
            node_data["total_specs"] = Resources.from_dict(node_data["specs"])
            # Remove the original "specs" key to avoid conflicts
            del node_data["specs"]
            
        if "resource_usage" in node_data and isinstance(node_data["resource_usage"], dict):
            node_data["resource_usage"] = Resources.from_dict(node_data["resource_usage"])
            
        # Convert status string to enum if needed
        if "status" in node_data and isinstance(node_data["status"], str):
            # Handle HEALTHY and DISCONNECTED status values
            if node_data["status"].upper() == "HEALTHY":
                node_data["status"] = NodeStatus.HEALTHY
            else:
                node_data["status"] = NodeStatus.DISCONNECTED
            
        # Convert services list or dict
        services_dict = {}
        if "services" in node_data:
            if isinstance(node_data["services"], list):
                # Convert list to dictionary
                for service_data in node_data["services"]:
                    service = ServiceMetricV2.from_dict(service_data)
                    services_dict[service.unique_id] = service
            elif isinstance(node_data["services"], dict):
                # Convert dict values
                for service_id, service_data in node_data["services"].items():
                    services_dict[service_id] = ServiceMetricV2.from_dict(service_data)
        
        node_data["services"] = services_dict
            
        return cls.model_validate(node_data)