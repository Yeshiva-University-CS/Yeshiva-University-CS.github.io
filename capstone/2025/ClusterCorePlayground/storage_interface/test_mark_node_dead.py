#!/usr/bin/env python3
"""
Test script for verifying the mark_node_dead method in the storage service wrapper.
This script tests the functionality to mark a node as dead in both TestStorage and EtcdStorage implementations.
"""

import os
import sys
import json
import time
import argparse
import random

# Add current and parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from storage_interface.storage_service_wrapper import StorageFactory, StorageService
from models.resources import Resources

def setup_test_node(storage, node_id):
    """
    Setup test data for a node in the storage system.
    Creates metrics, service data, and other information needed for testing mark_node_dead.
    
    Args:
        storage: StorageService instance
        node_id: ID of the node to set up
    """
    print(f"\n=== Setting up test data for node {node_id} ===")
    
    # Create node metrics data
    node_metrics = {
        "cpu": 30,
        "ram": 4096,
        "disk": 100,
    }
    
    # Create node specs
    node_specs = {
        "cpu": 64,
        "ram": 16384,
        "disk": 1000,
    }
    
    # Set up the node status as "HEALTHY"
    storage.put(f"/nodes/{node_id}/status", "HEALTHY")
    print(f"Set node status: /nodes/{node_id}/status = HEALTHY")
    
    # Set up node metrics
    storage.put(f"/nodeMetrics/{node_id}/current_usage", node_metrics)
    print(f"Set node metrics: /nodeMetrics/{node_id}/current_usage = {node_metrics}")
    
    # Set up service metrics for the node (simulating 3 services)
    for i in range(1, 4):
        service_id = f"service-{i}-{node_id}"
        service_metrics = {
            "cpu": random.randint(5, 25),
            "ram": random.randint(128, 1024),
            "disk": random.randint(10, 50),
        }
        storage.put(f"/serviceMetrics/{node_id}/{service_id}", service_metrics)
        print(f"Set service metrics: /serviceMetrics/{node_id}/{service_id} = {service_metrics}")
    
    # Set up last heartbeat timestamp
    storage.put(f"/nodeMetrics/{node_id}/last_heartbeat", str(int(time.time() * 1000)))
    print(f"Set last heartbeat: /nodeMetrics/{node_id}/last_heartbeat = {int(time.time() * 1000)}")
    
    print("Test data setup complete")
    return True

def verify_node_dead(storage, node_id):
    """
    Verify that a node has been marked as dead properly.
    
    Args:
        storage: StorageService instance
        node_id: ID of the node to verify
        
    Returns:
        bool: True if node is properly marked as dead, False otherwise
    """
    print(f"\n=== Verifying node {node_id} is marked as dead ===")
    
    # Check node status
    node_status = storage.get(f"/nodes/{node_id}/status")
    print(f"Node status: {node_status}")
    
    # Check if nodeMetrics are deleted
    node_metrics = storage.get_prefix(f"/nodeMetrics/{node_id}")
    print(f"Node metrics found: {len(node_metrics)} keys")
    
    # Check if serviceMetrics are deleted
    service_metrics = storage.get_prefix(f"/serviceMetrics/{node_id}")
    print(f"Service metrics found: {len(service_metrics)} keys")
    
    # Verify results
    if node_status == "dead" and len(node_metrics) == 0 and len(service_metrics) == 0:
        print("✅ Node successfully marked as dead")
        return True
    else:
        print("❌ Failed to properly mark node as dead")
        print(f"Status should be 'dead', got: {node_status}")
        print(f"Node metrics should be empty, found {len(node_metrics)} keys")
        print(f"Service metrics should be empty, found {len(service_metrics)} keys")
        return False

def test_mark_node_dead(storage_type='test', etcd_host='localhost', etcd_port=2379):
    """
    Test the mark_node_dead method of the StorageService.
    
    Args:
        storage_type (str): The type of storage to test ('test' or 'etcd')
        etcd_host (str): The host for etcd connection (only used if storage_type is 'etcd')
        etcd_port (int): The port for etcd connection (only used if storage_type is 'etcd')
    """
    print(f"=== Starting test_mark_node_dead with {storage_type.upper()} storage ===")
    
    # Create a storage instance based on the specified type
    if storage_type.lower() == 'etcd':
        print(f"Connecting to etcd at {etcd_host}:{etcd_port}...")
        storage = StorageFactory.create('etcd', host=etcd_host, port=etcd_port)
    else:
        storage = StorageFactory.create('test')
    
    # Create a unique node ID for testing
    node_id = f"test-node-{int(time.time())}"
    print(f"Using test node ID: {node_id}")
    
    # Set up test data for the node
    setup_result = setup_test_node(storage, node_id)
    if not setup_result:
        print("❌ Failed to set up test data, aborting test")
        return False
    
    # Call mark_node_dead
    print(f"\n=== Marking node {node_id} as dead ===")
    result = storage.mark_node_dead(node_id)
    
    if result:
        print("✅ Storage returned success for mark_node_dead operation")
    else:
        print("❌ Storage returned failure for mark_node_dead operation")
        return False
    
    # Verify the node was properly marked as dead
    verification_result = verify_node_dead(storage, node_id)
    
    # Clean up test data if using etcd (to avoid cluttering the real database)
    if storage_type.lower() == 'etcd':
        print(f"\n=== Cleaning up test data ===")
        storage.delete(f"/nodes/{node_id}/status")
        print("Cleanup completed")
    
    if verification_result:
        print("\n=== Test completed successfully ===")
        return True
    else:
        print("\n=== Test failed ===")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Test the storage service mark_node_dead method')
    parser.add_argument('--storage', choices=['test', 'etcd'], default='test', 
                        help='Storage type to test (test or etcd)')
    parser.add_argument('--host', default='localhost', 
                        help='Etcd host (only used with --storage=etcd)')
    parser.add_argument('--port', type=int, default=2379, 
                        help='Etcd port (only used with --storage=etcd)')
    
    args = parser.parse_args()
    
    # Run test with specified storage
    test_result = test_mark_node_dead(args.storage, args.host, args.port)
    
    # If testing both storage types is requested
    if args.storage == 'test' and test_result:
        answer = input("\nDo you want to test EtcdStorage as well? (y/n): ")
        if answer.lower() == 'y':
            test_mark_node_dead('etcd', args.host, args.port)
    elif args.storage == 'etcd' and test_result:
        answer = input("\nDo you want to test TestStorage as well? (y/n): ")
        if answer.lower() == 'y':
            test_mark_node_dead('test')