#!/usr/bin/env python3

import json
import time
import etcd3
import random
from enum import Enum
from datetime import datetime
from pydantic import BaseModel
from typing import Dict, List, Optional, Set

# Define the models
class Resources(BaseModel):
    cpu: int
    ram: int
    disk: int
    
    @property
    def get_cpu(self) -> int:
        return self.cpu
    
    @property
    def get_ram(self) -> int:
        return self.ram
    
    @property
    def get_disk(self) -> int:
        return self.disk
    
    def to_json_dict(self) -> dict:
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)

class NodeUsage(Resources):
    heartbeat: int
    
    @property
    def get_heartbeat(self) -> int:
        return self.heartbeat

class Status(str, Enum):
    DEPLOY_REQUESTED = 'deploy_requested'
    DEPLOYED = 'deployed'
    DEPLOYMENT_FAILED = 'deployment_failed'
    START_REQUESTED = 'start_requested'
    STARTED = 'started'
    STOP_REQUESTED = 'stop_requested'
    STOPPED = 'stopped'

class Service(BaseModel):
    service_name: str
    image_url: str
    number_of_replicas: int
    requested_resources: Resources
    
    @property
    def get_service_name(self) -> str:
        return self.service_name
    
    @property
    def get_image_url(self) -> str:
        return self.image_url
    
    @property
    def get_number_of_replicas(self) -> int:
        return self.number_of_replicas
    
    @property
    def get_requested_resources(self) -> Resources:
        return self.requested_resources
    
    def to_json_dict(self) -> dict:
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)

class ServiceInstance(Service):
    unique_id: str
    status: Status
    
    @property
    def get_unique_id(self) -> str:
        return self.unique_id
    
    @property
    def get_status(self) -> Status:
        return self.status
    
    def to_json_dict(self) -> dict:
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls.model_validate(data)

class PutEtcd:
    def __init__(self, host='localhost', port=2379):
        """Initialize with etcd connection details"""
        self.host = host
        self.port = port
        self.client = None
        self.iteration = 0
        
    def connect(self):
        """Connect to etcd"""
        try:
            self.client = etcd3.client(host=self.host, port=self.port)
            print(f"[{datetime.now()}] Connected to etcd at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"[{datetime.now()}] Error connecting to etcd: {e}")
            return False
    
    def clear_data(self):
        """Clear existing data in etcd"""
        if not self.client:
            if not self.connect():
                return False
        
        try:
            print(f"[{datetime.now()}] Clearing existing data...")
            self.client.delete_prefix('/Nodes')
            self.client.delete_prefix('/services')
            print("All data cleared.")
            return True
        except Exception as e:
            print(f"Error clearing data: {e}")
            return False
    
    def generate_node_specs(self) -> Resources:
        """Generate node specs (total available resources)."""
        return Resources(
            cpu=8,
            ram=32,
            disk=500
        )
    
    def generate_service_instance(self, service_name, node_name, replica_num, 
                                  requested_resources) -> ServiceInstance:
        """Generate a service instance with the given requested resources."""
        unique_id = f"{service_name}-{node_name}-{replica_num}"
        
        return ServiceInstance(
            unique_id=unique_id,
            # Set all services to STARTED status as requested
            status=Status.STARTED,
            service_name=service_name,
            image_url=f"docker.io/{service_name}:latest",
            number_of_replicas=1,
            requested_resources=requested_resources
        )
    
    def update_etcd_with_cluster(self):
        """Update etcd with our specific cluster configuration"""
        if not self.client:
            if not self.connect():
                return
        
        # Clear existing data
        self.clear_data()
        
        self.iteration += 1
        print(f"\n[{datetime.now()}] Populating etcd with cluster data (Iteration {self.iteration})...")
        
        # Define our cluster structure
        nodes = ['node1', 'node2']
        
        # Service distribution:
        # - node1: 'api-service', 'database-service'
        # - node2: 'web-service'
        node_services = {
            'node1': ['api-service', 'database-service'],
            'node2': ['web-service']
        }
        
        # For tracking service instances across nodes
        service_instances = {}
        
        # Track resource allocation and usage for each node
        node_allocations = {}
        node_service_usages = {}
        
        # Initialize node specs and resource tracking
        for node in nodes:
            node_specs = self.generate_node_specs()
            node_allocations[node] = {
                'cpu': 0,
                'ram': 0,
                'disk': 0
            }
            node_service_usages[node] = {
                'cpu': 0,
                'ram': 0,
                'disk': 0,
                'services': {}  # Will store service_id -> actual usage mapping
            }
            
            # Add node metrics - specs
            specs_key = f"/Nodes/{node}/node_metrics/Specs"
            self.client.put(specs_key, json.dumps(node_specs.to_json_dict()))
            print(f"Added specs: {specs_key}")
        
        # Populate services for each node
        for node, services in node_services.items():
            node_path = f'/Nodes/{node}'
            
            for service in services:
                service_id = f"{service}-{node}-1"  # Just one replica per service
                service_key = f"{node_path}/service_metrics/{service_id}"
                
                # Generate service resources
                if service == 'api-service':
                    requested_resources = Resources(cpu=2, ram=8, disk=50)
                elif service == 'database-service':
                    requested_resources = Resources(cpu=4, ram=16, disk=200)
                else:  # web-service
                    requested_resources = Resources(cpu=3, ram=12, disk=100)
                
                # Update node allocations
                node_allocations[node]['cpu'] += requested_resources.cpu
                node_allocations[node]['ram'] += requested_resources.ram
                node_allocations[node]['disk'] += requested_resources.disk
                
                # Track this instance for services structure
                if service not in service_instances:
                    service_instances[service] = []
                service_instances[service].append((node, 1, requested_resources))
                
                # Generate actual resource usage for the service (varies between 60-90% of allocation)
                # Change usage slightly in each iteration to simulate real usage fluctuations
                usage_factor = random.uniform(0.6, 0.9)
                service_usage = Resources(
                    cpu=int(requested_resources.cpu * usage_factor),
                    ram=int(requested_resources.ram * usage_factor),
                    disk=int(requested_resources.disk * usage_factor)
                )
                
                # Store service metrics (actual usage)
                self.client.put(service_key, json.dumps(service_usage.to_json_dict()))
                print(f"Added service metrics: {service_key}")
                
                # Track service usage for node totals
                node_service_usages[node]['cpu'] += service_usage.cpu
                node_service_usages[node]['ram'] += service_usage.ram
                node_service_usages[node]['disk'] += service_usage.disk
                node_service_usages[node]['services'][service_id] = service_usage
        
        # Generate node usage based on services plus some overhead
        for node in nodes:
            node_path = f'/Nodes/{node}'
            
            # Calculate total service usage
            cpu_usage = node_service_usages[node]['cpu']
            ram_usage = node_service_usages[node]['ram']
            disk_usage = node_service_usages[node]['disk']
            
            # Add random overhead (5-15%)
            overhead_factor = random.uniform(1.05, 1.15)
            
            # Create node usage
            usage = NodeUsage(
                cpu=min(int(cpu_usage * overhead_factor), 8),
                ram=min(int(ram_usage * overhead_factor), 32),
                disk=min(int(disk_usage * overhead_factor), 500),
                heartbeat=int(time.time())
            )
            
            # Store node current usage
            current_usage_key = f"{node_path}/node_metrics/Current_usage"
            self.client.put(current_usage_key, json.dumps(usage.model_dump()))
            print(f"Added current usage: {current_usage_key}")
        
        # Populate /services structure
        for service_name, instances in service_instances.items():
            for node, replica, resources in instances:
                instance = self.generate_service_instance(service_name, node, replica, resources)
                service_key = f"/services/{service_name}/{instance.unique_id}"
                self.client.put(service_key, json.dumps(instance.to_json_dict()))
                print(f"Added service instance: {service_key}")
        
        print(f"\n[{datetime.now()}] Cluster data update complete for iteration {self.iteration}.")
        
        # Print service IDs for clarity
        service_ids = []
        for service, instances in service_instances.items():
            for node, replica, _ in instances:
                service_ids.append(f"{service}-{node}-{replica}")
        
        print("\nService IDs in the cluster:")
        for service_id in service_ids:
            print(f"- {service_id}")
    
    def run(self):
        """Main method to run continuous etcd updates every 9 seconds"""
        try:
            print(f"[{datetime.now()}] Starting continuous etcd updates every 9 seconds. Press Ctrl+C to stop.")
            
            while True:
                self.update_etcd_with_cluster()
                print(f"[{datetime.now()}] Sleeping for 9 seconds before next update...")
                time.sleep(9)
                
        except KeyboardInterrupt:
            print(f"\n[{datetime.now()}] Program terminated by user.")
        except Exception as e:
            print(f"\n[{datetime.now()}] An error occurred: {e}")
            raise e

if __name__ == "__main__":
    # Run the etcd updater
    etcd_updater = PutEtcd()
    etcd_updater.run()