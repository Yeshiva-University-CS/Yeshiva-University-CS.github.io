from typing import Dict, List, Optional
from pydantic import BaseModel

from .node_metric import NodeMetricV2

class ClusterMetricV2(BaseModel):
    """Cluster metrics that track resources across all nodes"""
    nodes: Dict[str, NodeMetricV2] = {}
    
    def add_node(self, node: NodeMetricV2):
        """Add a node to the cluster metrics"""
        self.nodes[node.get_node_id] = node
    
    def get_node(self, node_id: str) -> Optional[NodeMetricV2]:
        """Get a node by ID"""
        return self.nodes.get(node_id)
    
    def remove_node(self, node_id: str):
        """Remove a node from the cluster metrics"""
        if node_id in self.nodes:
            del self.nodes[node_id]
    
    def get_service(self, service_id: str) -> Optional[tuple]:
        """
        Get a service by ID across all nodes
        Returns a tuple of (node_id, service) if found, None otherwise
        """
        for node_id, node in self.nodes.items():
            service = node.get_service(service_id)
            if service:
                return (node_id, service)
        return None
    
    def total_cpu_capacity(self) -> int:
        """Calculate total CPU capacity across all nodes"""
        return sum(node.get_total_specs.get_cpu for node in self.nodes.values())
    
    def total_ram_capacity(self) -> int:
        """Calculate total RAM capacity across all nodes"""
        return sum(node.get_total_specs.get_ram for node in self.nodes.values())
    
    def total_disk_capacity(self) -> int:
        """Calculate total disk capacity across all nodes"""
        return sum(node.get_total_specs.get_disk for node in self.nodes.values())
    
    def total_cpu_usage(self) -> int:
        """Calculate total CPU usage across all nodes"""
        return sum(node.get_resource_usage.get_cpu for node in self.nodes.values())
    
    def total_ram_usage(self) -> int:
        """Calculate total RAM usage across all nodes"""
        return sum(node.get_resource_usage.get_ram for node in self.nodes.values())
    
    def total_disk_usage(self) -> int:
        """Calculate total disk usage across all nodes"""
        return sum(node.get_resource_usage.get_disk for node in self.nodes.values())
    
    def cpu_usage_percent(self) -> float:
        """Calculate cluster-wide CPU usage percentage"""
        capacity = self.total_cpu_capacity()
        return (self.total_cpu_usage() / capacity * 100) if capacity > 0 else 0
    
    def ram_usage_percent(self) -> float:
        """Calculate cluster-wide RAM usage percentage"""
        capacity = self.total_ram_capacity()
        return (self.total_ram_usage() / capacity * 100) if capacity > 0 else 0
    
    def disk_usage_percent(self) -> float:
        """Calculate cluster-wide disk usage percentage"""
        capacity = self.total_disk_capacity()
        return (self.total_disk_usage() / capacity * 100) if capacity > 0 else 0
    
    def count_services_by_status(self) -> Dict[str, int]:
        """Count services by status across all nodes"""
        status_counts = {}
        for node in self.nodes.values():
            for service in node.get_services.values():  # Iterate through dictionary values
                status_value = service.get_status.value
                status_counts[status_value] = status_counts.get(status_value, 0) + 1
        return status_counts
    
    def to_json_dict(self) -> dict:
        """Convert to JSON dictionary"""
        return {
            "nodes": {node_id: node.to_json_dict() for node_id, node in self.nodes.items()},
            "total_cpu_capacity": self.total_cpu_capacity(),
            "total_ram_capacity": self.total_ram_capacity(),
            "total_disk_capacity": self.total_disk_capacity(),
            "total_cpu_usage": self.total_cpu_usage(),
            "total_ram_usage": self.total_ram_usage(), 
            "total_disk_usage": self.total_disk_usage(),
            "cpu_usage_percent": self.cpu_usage_percent(),
            "ram_usage_percent": self.ram_usage_percent(),
            "disk_usage_percent": self.disk_usage_percent(),
            "service_status_counts": self.count_services_by_status()
        }

    # Detailed print method for ClusterMetricV2
    def print_details(self):
        """Print detailed information about the cluster"""
        print("======= Cluster Metrics =======")
        print(f"Total Nodes: {len(self.nodes)}")
        print(f"Resource Utilization:")
        print(f"  CPU: {self.total_cpu_usage()} / {self.total_cpu_capacity()} ({self.cpu_usage_percent():.1f}%)")
        print(f"  RAM: {self.total_ram_usage()} / {self.total_ram_capacity()} ({self.ram_usage_percent():.1f}%)")
        print(f"  Disk: {self.total_disk_usage()} / {self.total_disk_capacity()} ({self.disk_usage_percent():.1f}%)")
        
        # Print service status counts
        status_counts = self.count_services_by_status()
        print("Service Status Counts:")
        for status, count in status_counts.items():
            print(f"  {status}: {count}")
        
        # Print node summary
        print("\nNode Summary:")
        for node_id, node in self.nodes.items():
            print(f"  Node {node_id}: {node.status.value}, {len(node.services)} services, "
                f"CPU: {node.cpu_usage_percent():.1f}%, RAM: {node.ram_usage_percent():.1f}%")

    
    @classmethod
    def from_dict(cls, data: dict):
        """Create instance from dictionary"""
        # Copy the data to avoid modifying the original
        cluster_data = data.copy()
        
        # Convert nodes dictionary
        if "nodes" in cluster_data and isinstance(cluster_data["nodes"], dict):
            cluster_data["nodes"] = {
                node_id: NodeMetricV2.from_dict(node_data) 
                for node_id, node_data in cluster_data["nodes"].items()
            }
            
        return cls.model_validate(cluster_data)
    
    def get_all_service_ids(self) -> List[str]:
        """
        Get a list of all service IDs across all nodes in the cluster
        
        Returns:
            List[str]: List of all service IDs in the cluster
        """
        service_ids = set()
        for node in self.nodes.values():
            # Add all service IDs from this node's services dictionary
            service_ids.update(node.get_services.keys())
        return service_ids
    
    def get_all_stopped_service_ids(self) -> set[str]:
        """
        Get a list of all service IDs across all nodes in the cluster
        that have a status of 'STOPPED'
        
        Returns:
            List[str]: List of all service IDs with STOPPED status in the cluster
        """
        stopped_service_ids = set()
        for node in self.nodes.values():
            stopped_service_ids.update(node.get_stopped_service_ids())
        return stopped_service_ids