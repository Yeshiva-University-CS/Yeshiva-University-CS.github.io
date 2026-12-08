import asyncio
import os
import socket
import sys
import json
import signal
import argparse
import time
import random
from typing import Dict, List, Optional, Callable, Any, TypeVar

import httpx
import psutil

# Import TestStorage from the same directory
from StorageForNMTest import TestStorage
from models.configuration import Configuration

# Add current and parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from fastapi import FastAPI, HTTPException, Body, Depends
import uvicorn
from storage_interface.storage_service_wrapper import EtcdStorage, StorageService

# Import existing models
from models.service import Service
from models.service_instance import ServiceInstance, Status
from models.resources import Resources
from models.container_metrics import Cresources

# Define a generic type for function return
T = TypeVar('T')

# Retry decorator with exponential backoff
def retry_with_backoff(max_retries: int = 5, initial_delay: float = 0.5, max_delay: float = 10.0, backoff_factor: float = 2.0):
    """
    Retry decorator with exponential backoff for handling transient errors.

    Args:
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Factor by which the delay increases with each retry

    Returns:
        Decorated function that will retry on exceptions
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        def wrapper(*args, **kwargs) -> T:
            delay = initial_delay
            last_exception = None

            for retry in range(max_retries + 1):  # +1 for the initial attempt
                try:
                    if retry > 0:
                        print(f"Retry attempt {retry}/{max_retries} for {func.__name__}")
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if retry == max_retries:
                        print(f"Max retries ({max_retries}) reached for {func.__name__}")
                        raise

                    # Add jitter to avoid thundering herd problem
                    jitter = random.uniform(0, 0.1 * delay)
                    sleep_time = min(delay + jitter, max_delay)

                    print(f"Error in {func.__name__}: {e}. Retrying in {sleep_time:.2f} seconds...")
                    time.sleep(sleep_time)

                    # Increase delay for next retry
                    delay = min(delay * backoff_factor, max_delay)

            # This should never be reached due to the raise in the loop
            raise last_exception
        return wrapper
    return decorator

# Create FastAPI app
app = FastAPI(title="Node Manager API")
storage_client=None
storage = None  # Will be initialized in initialize_storage
test=None

async def get_configuration() -> Configuration:
    config_url = f"http://{control_plane_ip}/getConfiguration"
    print(f"Fetching configuration from {config_url}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(config_url)
            response.raise_for_status()
            config_data = response.json()
            print(f"Configuration fetched successfully: {config_data}")
            return Configuration.from_dict(config_data)
    except httpx.HTTPStatusError as e:
        print(f"Error fetching configuration: {e}")
        sys.exit(1)

def get_storage_client() -> StorageService:
    """Get or initialize storage client"""
    global storage_client
    global etcd_port
    global test

    if storage_client is not None:
        return storage_client

    # EtcdStorage constructor already handles connection
    if test:
        # Use TestStorage for testing
        storage_client = TestStorage(host="127.0.0.1", port=2379)
        print("Using TestStorage for testing")
        return storage_client

    print(f"Connecting to etcd at {control_plane_ip}:{etcd_port}")

    # Create a new etcd client with connection
    try:
        storage_client = EtcdStorage(host=control_plane_ip, port=etcd_port)
        # Test the connection
        storage_client.get("/test-connection-key")
        print("Successfully connected to etcd")
        return storage_client
    except Exception as e:
        print(f"Warning: Initial connection to etcd failed: {e}")
        print("Creating client anyway - operations will be retried with backoff")
        # Create the client anyway, operations will be retried
        storage_client = EtcdStorage(host=control_plane_ip, port=etcd_port)
        return storage_client




def get_system_specs():
    cpu_count = psutil.cpu_count(logical=True)
    ram = psutil.virtual_memory().total // (1024 ** 3)  # Convert bytes to GB
    disk = psutil.disk_usage('/').total // (1024 ** 3)  # Convert bytes to GB

    return Resources.from_dict({
        "cpu": cpu_count,
        "ram": ram,
        "disk": disk
    })


@retry_with_backoff(max_retries=5, initial_delay=1.0, max_delay=15.0)
def register_worker_with_storage(worker_name: str, specs: Resources, resources: Resources) -> bool:
    """
    Register worker with storage with retry logic.

    Args:
        worker_name: Name of the worker node
        specs: System specifications
        resources: Current resource usage

    Returns:
        bool: True if successful

    Raises:
        Exception: If all retries fail
    """
    global storage
    storage.register_worker(worker_name, specs, resources)
    print(f"Worker node {worker_name} registered with storage")
    return True

# Initialize storage and register with it
def initialize_storage(worker_name: str):
    """Initialize storage connection and register worker"""
    global storage
    try:
        # Get storage client
        storage = get_storage_client()

        # Create a resources object for current usage with 0 for each value
        values = {
            "cpu": 0,
            "ram": 0,
            "disk": 0
        }
        resources = Resources.from_dict(values)

        # Register worker with storage using retry logic
        try:
            register_worker_with_storage(worker_name, get_system_specs(), resources)
        except Exception as e:
            print(f"Warning: Failed to register worker after all retries: {e}")
            # Continue execution even if registration fails
            # The worker will try to register again on the next restart

        return True
    except Exception as e:
        print(f"Error initializing storage: {e}")
        return False



# API endpoints
@app.post("/services/deploy")
async def deploy_service(service_instance: ServiceInstance):
    """Deploy a service"""
    unique_id = service_instance.get_unique_id
    if not storage:
        raise HTTPException(status_code=500, detail="Storage not initialized")

    print(f"Requesting deploy for service instance: {service_instance.get_unique_id}")
    #send request to pod manager to deploy service with pm_port/deploy
    try:
        # Send request to pod manager to deploy service
        url = f"http://{worker_ip}:{pm_port}/deploy"
        print(url)
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=service_instance.model_dump())
            response.raise_for_status()

        print(f"Deploy request sent successfully for service instance: {unique_id}")

        # Update the status from DEPLOY_REQUESTED to DEPLOYED with retry logic
        try:
            update_service_status(worker_name, unique_id, Status.DEPLOYED, Status.DEPLOY_REQUESTED)
        except Exception as e:
            print(f"Warning: Failed to update status after deployment: {e}")
            # Continue execution even if status update fails

        return {"status": "success", "message": f"Service instance {unique_id} deploy request sent successfully"}
    except httpx.HTTPStatusError as e:
        error_msg = f"Error sending deploy request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)
    except Exception as e:
        error_msg = f"Error processing deploy request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@app.post("/services/start")
async def start_service(service_instance: ServiceInstance):
    """Start a service"""
    unique_id = service_instance.get_unique_id
    if not storage:
        raise HTTPException(status_code=500, detail="Storage not initialized")

    print(f"Requesting start for service instance: {service_instance.get_unique_id}")

    try:
        # Send request to pod manager to start service
        url = f"http://{worker_ip}:{pm_port}/start"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=service_instance.model_dump())
            response.raise_for_status()

        print(f"Start request sent successfully for service instance: {unique_id}")

        # Update the status from START_REQUESTED to STARTED with retry logic
        try:
            update_service_status(worker_name, unique_id, Status.STARTED, Status.START_REQUESTED)
        except Exception as e:
            print(f"Warning: Failed to update status after starting service: {e}")
            # Continue execution even if status update fails

        return {"status": "success", "message": f"Service instance {unique_id} start request sent successfully"}
    except httpx.HTTPStatusError as e:
        error_msg = f"Error sending start request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)
    except Exception as e:
        error_msg = f"Error processing start request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@app.post("/services/stop")
async def stop_service(service_instance: ServiceInstance):
    """Stop a service"""
    unique_id = service_instance.get_unique_id
    if not storage:
        raise HTTPException(status_code=500, detail="Storage not initialized")

    print(f"Requesting stop for service instance: {service_instance.get_unique_id}")

    try:
        # Send request to pod manager to stop service
        url = f"http://{worker_ip}:{pm_port}/stop"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=service_instance.model_dump())
            response.raise_for_status()

        print(f"Stop request sent successfully for service instance: {unique_id}")

        # Update the status from STOP_REQUESTED to STOPPED with retry logic
        try:
            update_service_status(worker_name, unique_id, Status.STOPPED, Status.STOP_REQUESTED)
        except Exception as e:
            print(f"Warning: Failed to update status after stopping service: {e}")
            # Continue execution even if status update fails

        return {"status": "success", "message": f"Service instance {unique_id} stop request sent successfully"}
    except httpx.HTTPStatusError as e:
        error_msg = f"Error sending stop request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)
    except Exception as e:
        error_msg = f"Error processing stop request for service instance {unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@retry_with_backoff(max_retries=5, initial_delay=1.0, max_delay=15.0)
def update_service_status(worker_name: str, service_instance_id: str, new_status: Status, old_status: Status) -> bool:
    """
    Update the status of a service instance with retry logic.

    Args:
        worker_name: Name of the worker node
        service_instance_id: ID of the service instance
        new_status: New status to set
        old_status: Current status

    Returns:
        bool: True if successful

    Raises:
        Exception: If all retries fail
    """
    global storage
    print(f"Updating status for service instance: {service_instance_id} from {old_status} to {new_status}")
    storage.change_status(worker_name, service_instance_id, new_status, old_status)
    print(f"Status updated successfully for service instance: {service_instance_id}")
    return True

@app.post("/services/change_status/{service_instance_id}")
async def change_status(service_instance_id: str, old_status: Status, new_status: Status):
    """Change the status of a service instance"""
    if not storage:
        raise HTTPException(status_code=500, detail="Storage not initialized")

    try:
        print(f"Requesting status change for service instance: {service_instance_id} from {old_status} to {new_status}")

        # Update the status with retry logic
        update_service_status(worker_name, service_instance_id, new_status, old_status)

        # If deployment failed, notify the API gateway
        if new_status == Status.DEPLOYMENT_FAILED:
            url = f"http://{api_gateway}/api/services/deployment_failed/{service_instance_id}"
            async with httpx.AsyncClient() as client:
                response = await client.post(url)
                response.raise_for_status()
            print(f"Deployment failed notification sent for: {service_instance_id}")

        return {"status": "success", "message": f"Status changed from {old_status} to {new_status}"}
    except Exception as e:
        error_msg = f"Error changing status for service instance {service_instance_id}: {e}"
        print(error_msg)
        # Return success even if we couldn't update the status after all retries
        # This prevents the API from failing when etcd is temporarily unavailable
        return {"status": "warning", "message": f"Operation completed but status update may have failed: {e}"}

@app.post("/services/reschedule")
async def reschedule_service(service_instance: ServiceInstance):
    try:
        transaction = storage.reschedule_service(service_instance, worker_name)
        status_value = service_instance.get_status.value.lower()
        if status_value in ['deployed', 'deploy_requested']:
            action = 'deploy'
        elif status_value in ['started', 'start_requested']:
            action = 'start'
        elif status_value in ['stopped', 'stop_requested']:
            action = 'stop'
        url = f"http://{worker_ip}:{pm_port}/{action}"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=service_instance.model_dump())
            response.raise_for_status()

        # Execute the transaction
        success, _ = storage.client.transaction(
            compare=[],  # No preconditions
            success=transaction,
            failure=[]
        )
        print(f"Reschedule request sent successfully for service instance: {service_instance.get_unique_id}")
        return {"status": "success", "message": f"Service instance {service_instance.get_unique_id} reschedule request sent successfully"}
    except httpx.HTTPStatusError as e:
        error_msg = f"Error sending reschedule request for service instance {service_instance.get_unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)
    except Exception as e:
        error_msg = f"Error processing reschedule request for service instance {service_instance.get_unique_id}: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


# Add this code right after the other API endpoints, before the signal_handler function

@app.get("/healthy")
async def health_check():
    """
    Health check endpoint to verify the service is running.
    
    Returns:
        dict: Status information including storage connectivity, worker details, and system resources
    """
    try:
        # Check if storage is initialized
        storage_status = "connected" if storage else "not connected"
        
        # Get current system resources
        current_resources = get_system_specs()
        
        # Return health information
        return {
            "status": "healthy",
            "worker_name": worker_name,
            "worker_ip": worker_ip,
            "storage_status": storage_status,
            "etcd_connection": f"{control_plane_ip}:{etcd_port}",
            "pod_manager": f"{worker_ip}:{pm_port}",
            "system_resources": current_resources.model_dump(),
            "timestamp": time.time()
        }
    except Exception as e:
        error_msg = f"Health check failed: {e}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

@app.post("/services/metrics")
async def update_service_metrics(metrics: Dict[str, Dict[str, float]] = Body(...)):
    """
    Update service metrics in storage
    
    Expected payload format:
    {
        "service_name-node_id-replica_number": {
            "cpu": float,
            "ram": float,
            "disk": float
        }
    }
    
    Example:
    {
        "amazon-node4-1": {
            "cpu": 0.35,
            "ram": 0.02,
            "disk": 0.0
        }
    }
    """
    if not storage:
        raise HTTPException(status_code=500, detail="Storage not initialized")
    
    print(f"Received metrics request with data: {metrics}")
    
    try:
        for service_id, resource_data in metrics.items():
            print(f"Processing metrics for {service_id}: {resource_data}")
            
            # Pass the raw dict directly to put_container_metric
            # The function will create a Cresources object internally
            storage.put_container_metric(service_id, resource_data)
            
        return {"status": "success", "message": f"Updated metrics for {len(metrics)} services"}
    except ValueError as e:
        error_msg = f"Validation error: {str(e)}"
        print(error_msg)
        raise HTTPException(status_code=400, detail=error_msg)
    except Exception as e:
        error_msg = f"Error updating service metrics: {str(e)}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

def signal_handler(sig, frame):
    """Handle termination signals"""
    print("Received termination signal, shutting down...")
    sys.exit(0)

if __name__ == "__main__":
    resources=get_system_specs()
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # test=os.environ.get("Test")
    test = False
    control_plane_ip = os.environ.get("ControlPlaneIP")
    # get configuration object
    config = asyncio.run(get_configuration())

    worker_name = os.environ.get("WorkerName")
    print(f"Machine Name: {worker_name}")

    for worker in config.get_workers:
        if worker.get_name == worker_name:
            worker_ip = worker.get_ip
            break

    service_to_port = config.service_to_port
    pm_port = service_to_port["pod_manager"]
    etcd_port = service_to_port["etcd"]
    api_gateway = f"{control_plane_ip}"
    worker_ips = {worker.get_name: worker.get_ip for worker in config.get_workers}
    print(f"Worker Name: {worker_name}")
    print(f"Pod Manager Port: {pm_port}")
    print(f"Etcd Port: {etcd_port}")
    print(f"API Gateway: {api_gateway}")

    # Initialize storage
    if not initialize_storage(worker_name):
        print("Failed to initialize storage")
        sys.exit(1)

    print(f"worker node {worker_name} running at http://0.0.0.0:80")
    # Start the FastAPI server
    uvicorn.run(app, host="0.0.0.0", port=80)
