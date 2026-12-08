#!/usr/bin/env python3
"""
Test script for verifying the change_status method in the storage service wrapper.
This script tests changing the status of a service instance through different status transitions
using both TestStorage and EtcdStorage implementations.
"""

import os
import sys
import json
import time
import argparse
from enum import Enum

# Add current and parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from storage_interface.storage_service_wrapper import StorageFactory, StorageService
from models.service_instance import ServiceInstance, Status
from models.resources import Resources

def test_change_status(storage_type='test', etcd_host='localhost', etcd_port=2379):
    """
    Test the change_status method of the StorageService.
    
    Args:
        storage_type (str): The type of storage to test ('test' or 'etcd')
        etcd_host (str): The host for etcd connection (only used if storage_type is 'etcd')
        etcd_port (int): The port for etcd connection (only used if storage_type is 'etcd')
    """
    print(f"=== Starting test_change_status with {storage_type.upper()} storage ===")
    
    # Create a storage instance based on the specified type
    if storage_type.lower() == 'etcd':
        print(f"Connecting to etcd at {etcd_host}:{etcd_port}...")
        storage = StorageFactory.create('etcd', host=etcd_host, port=etcd_port)
    else:
        storage = StorageFactory.create('test')
    
    # Worker name for testing
    worker_name = "test-worker-1"
    
    # Service name and ID for testing
    service_name = "test-service"
    service_id = f"{service_name}-{int(time.time())}"  # Add timestamp to make unique each run
    
    # Create a test service instance with initial status DEPLOY_REQUESTED
    service_instance_data = {
        "unique_id": service_id,
        "status": "deploy_requested",
        "service_name": service_name,
        "image_url": "test-image-url",
        "number_of_replicas": 1,
        "requested_resources": {
            "cpu": 2,
            "ram": 4,
            "disk": 10
        }
    }
    
    service_instance = ServiceInstance.from_dict(service_instance_data)
    print(f"Created service instance: {service_instance}")
    
    # First deployment
    print("\n1. Testing initial deployment (DEPLOY_REQUESTED)")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.DEPLOY_REQUESTED,
        service_instance=service_instance
    )
    
    if result:
        print("✅ Successfully changed status to DEPLOY_REQUESTED")
    else:
        print("❌ Failed to change status to DEPLOY_REQUESTED")
    
    # Verify the service was stored correctly
    services = storage.get_service_instances_for_service(service_name)
    print(f"Retrieved services: {services}")
    
    # Change to DEPLOYED
    print("\n2. Testing transition to DEPLOYED")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.DEPLOYED,
        old_status=Status.DEPLOY_REQUESTED
    )
    
    if result:
        print("✅ Successfully changed status to DEPLOYED")
    else:
        print("❌ Failed to change status to DEPLOYED")
    
    # Change to START_REQUESTED
    print("\n3. Testing transition to START_REQUESTED")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.START_REQUESTED,
        old_status=Status.DEPLOYED
    )
    
    if result:
        print("✅ Successfully changed status to START_REQUESTED")
    else:
        print("❌ Failed to change status to START_REQUESTED")
    
    # Change to STARTED
    print("\n4. Testing transition to STARTED")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.STARTED,
        old_status=Status.START_REQUESTED
    )
    
    if result:
        print("✅ Successfully changed status to STARTED")
    else:
        print("❌ Failed to change status to STARTED")
    
    # Change to STOP_REQUESTED
    print("\n5. Testing transition to STOP_REQUESTED")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.STOP_REQUESTED,
        old_status=Status.STARTED
    )
    
    if result:
        print("✅ Successfully changed status to STOP_REQUESTED")
    else:
        print("❌ Failed to change status to STOP_REQUESTED")
    
    # Change to STOPPED
    print("\n6. Testing transition to STOPPED")
    result = storage.change_status(
        worker_name=worker_name,
        service_key=service_instance.unique_id,
        new_status=Status.STOPPED,
        old_status=Status.STOP_REQUESTED
    )
    
    if result:
        print("✅ Successfully changed status to STOPPED")
    else:
        print("❌ Failed to change status to STOPPED")
    
    # Test an invalid transition (STOPPED -> STOP_REQUESTED should fail)
    print("\n7. Testing invalid transition (STOPPED -> STOP_REQUESTED)")
    try:
        result = storage.change_status(
            worker_name=worker_name,
            service_key=service_instance.unique_id,
            new_status=Status.STOP_REQUESTED,
            old_status=Status.STOPPED
        )
        print("❌ Invalid transition unexpectedly succeeded")
    except ValueError as e:
        print(f"✅ Correctly caught invalid transition: {e}")
    
    # Clean up - delete the test service from storage
    if storage_type.lower() == 'etcd':
        print("\n=== Cleaning up test data ===")
        storage.delete_prefix(f"/services/{service_name}/{service_id}")
        storage.delete_prefix(f"/nodes/{worker_name}")
        print("Cleanup completed")
    
    print("\n=== Test completed successfully ===")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Test the storage service change_status method')
    parser.add_argument('--storage', choices=['test', 'etcd'], default='test', 
                        help='Storage type to test (test or etcd)')
    parser.add_argument('--host', default='localhost', 
                        help='Etcd host (only used with --storage=etcd)')
    parser.add_argument('--port', type=int, default=2379, 
                        help='Etcd port (only used with --storage=etcd)')
    
    args = parser.parse_args()
    
    # Run tests with specified storage
    test_change_status(args.storage, args.host, args.port)
    
    # If testing both, run a second time with the other storage type
    if args.storage == 'test':
        answer = input("\nDo you want to test EtcdStorage as well? (y/n): ")
        if answer.lower() == 'y':
            test_change_status('etcd', args.host, args.port)
    elif args.storage == 'etcd':
        answer = input("\nDo you want to test TestStorage as well? (y/n): ")
        if answer.lower() == 'y':
            test_change_status('test')