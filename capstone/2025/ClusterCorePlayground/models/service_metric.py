from typing import Optional
import time
from pydantic import BaseModel

from models.service_instance import Status, ServiceInstance
from models.resources import Resources
from models.container_metrics import Cresources

class ServiceMetricV2(ServiceInstance):
    """
    Enhanced service metric that inherits from ServiceInstance and adds
    resource usage tracking and timestamp information
    """
    # Current resource usage
    resource_usage: Cresources
    
    # Add timestamp for when this metric was recorded
    heartbeat_timestamp: int  # Unix timestamp (milliseconds)
    
    @property
    def get_resource_usage(self) -> Cresources:
        return self.resource_usage
    
    @property
    def get_heartbeat_timestamp(self) -> int:
        return self.heartbeat_timestamp
    
    def cpu_usage_percent(self) -> float:
        """Calculate CPU usage as percentage of allocation (requested)"""
        return self.resource_usage.get_cpu
    
    def ram_usage_percent(self) -> float:
        """Calculate RAM usage as percentage of allocation (requested)"""
        return self.resource_usage.get_ram
    
    def disk_usage_percent(self) -> float:
        """Calculate disk usage as percentage of allocation (requested)"""
        return self.resource_usage.get_disk
    
    def update_usage(self, new_resource_usage: Resources):
        """Update resource usage and timestamp"""
        pass
    
    def to_json_dict(self) -> dict:
        """Convert to JSON dictionary"""
        # Get base dictionary from parent class
        base_dict = super().to_json_dict()
        
        # Add metric-specific fields
        metric_dict = {
            "resource_usage": self.resource_usage.to_json_dict(),
            "heartbeat_timestamp": self.heartbeat_timestamp,
            "cpu_usage_percent": self.cpu_usage_percent(),
            "ram_usage_percent": self.ram_usage_percent(),
            "disk_usage_percent": self.disk_usage_percent()
        }
        
        # Combine dictionaries
        return {**base_dict, **metric_dict}

    # Updated print_details method to work with Cresources
    def print_details(self):
        """Print detailed information about the service"""
        print(f"=== Service: {self.unique_id} ===")
        print(f"Status: {self.status.value}")
        print(f"Type: {self.service_name}")
        print(f"Resource Usage:")
        # Since resource_usage is now a Cresources object that contains percentages directly,
        # we display the percentages as they are
        print(f"  CPU: {self.cpu_usage_percent():.1f}%")
        print(f"  RAM: {self.ram_usage_percent():.1f}%") 
        print(f"  Disk: {self.disk_usage_percent():.1f}%")
        print(f"image URL: {self.image_url}")
        print(f"Number of replicas: {self.number_of_replicas}")
        
    @classmethod
    def from_dict(cls, data: dict):
        """Create instance from dictionary"""
        # Copy the data to avoid modifying the original
        metric_data = data.copy()
        
        # Convert nested dictionaries to their proper objects
        if "resource_usage" in metric_data and isinstance(metric_data["resource_usage"], dict):
            metric_data["resource_usage"] = Cresources.from_dict(metric_data["resource_usage"])
            
        # Convert status string to enum if needed
        if "status" in metric_data and isinstance(metric_data["status"], str):
            metric_data["status"] = Status(metric_data["status"])
            
        return cls.model_validate(metric_data)
    
    @classmethod
    def from_service_instance(cls, service_instance: ServiceInstance, resource_usage: Cresources):
        """Create a ServiceMetricV2 from a ServiceInstance and usage data"""
        # Get all fields from the service instance
        service_dict = service_instance.to_json_dict()
        
        # Create the basic data structure
        metric_data = {
            **service_dict,
            "resource_usage": resource_usage,
            "heartbeat_timestamp": int(time.time() * 1000)  # Current timestamp in milliseconds
        }
        
        # Create the object (validation will happen automatically)
        return cls(**metric_data)