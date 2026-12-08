import socket
import threading
import time
from fastapi import FastAPI, HTTPException, Depends
import httpx

# Added for client HTTP request routing
from aio_pika import Message
import aio_pika

from contextlib import asynccontextmanager

# Import from the correct module path
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rabbitmq.rabbitmq_client import on_message, response_futures
import logging
import uuid

import json
import asyncio
# Add the parent directory to sys.path

from models.service_instance import ServiceInstance, Status
from models.resources import Resources
from models.service import Service
from models.client_request import ClientRequest

from storage_interface.storage_service_wrapper import EtcdStorage, StorageService

from typing import Dict, List
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    global connection, channel, reply_to_queue_name

    # Connection retry configuration
    max_retries = 5
    retry_delay = 5  # seconds

    for attempt in range(1, max_retries + 1):
        try:
            print(
                f"Attempting to connect to RabbitMQ (attempt {attempt}/{max_retries})..."
            )

            # Connect to RabbitMQ
            connection = await aio_pika.connect_robust(
                "amqp://guest:REDACTED@192.168.8.101:5672/",
                timeout=30,  # Increase connection timeout
            )

            # Create channel
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=1)
            print("Channel QoS set with prefetch_count=1")

            hostname = socket.gethostname()
            is_node1 = "cp1" in hostname or hostname == "cp1"
            print(f"Hostname: {hostname}")
            print(f"Is this node node1? {is_node1}")

            # Declare response queue
            client_response = await channel.declare_queue(
                name=reply_to_queue_name,
                durable=False,
                auto_delete=True,
            )

            # Start consuming in a background task to avoid blocking
            if is_node1:
                print(f"This instance ({hostname}) will consume client responses")
                consumer_task = asyncio.create_task(client_response.consume(on_message))
            else:
                print(f"This instance ({hostname}) will NOT consume client responses")
                consumer_task = None
            asyncio.create_task(try_to_become_leader())

            print("RabbitMQ connection established successfully")

            # Yield control back to FastAPI
            yield

            # Cleanup after API shuts down
            print("Cleaning up RabbitMQ resources...")
            if consumer_task:  # Check if consumer_task is not None before canceling
                consumer_task.cancel()  # Cancel the consumer task
            await connection.close()
            print("RabbitMQ connection closed")

            # Successfully connected and completed, exit the retry loop
            return
        except aio_pika.exceptions.AMQPConnectionError as e:
            # This specifically catches connection errors
            if (
                "Connection refused" in str(e)
                or "Connect call failed" in str(e)
                or "connection reset" in str(e)
                or "Connection reset by peer" in str(e)
                or "Connection closed" in str(e)
            ):
                if attempt < max_retries:
                    print(
                        f"Connection refused (attempt {attempt}/{max_retries}). Retrying in {retry_delay} seconds..."
                    )
                    await asyncio.sleep(retry_delay)
                    # Increase backoff time with each attempt
                    retry_delay = min(retry_delay * 1.5, 30)  # Cap at 30 seconds
                else:
                    print(f"Failed to connect after {max_retries} attempts. Giving up.")
                    logging.error(f"RabbitMQ connection failed: {str(e)}")
                    connection = None
                    channel = None
                    asyncio.create_task(try_to_become_leader())
                    yield  # Still need to yield to let FastAPI start
            else:
                # For other AMQP errors, don't retry
                print(f"AMQP error: {str(e)}")
                connection = None
                channel = None
                asyncio.create_task(try_to_become_leader())
                yield
                break
        except Exception as e:
            # General error handling
            print(f"Error in RabbitMQ connection: {str(e)}")
            # If we've already yielded, we should still yield again to avoid breaking FastAPI
            if "connection" in locals() and connection:
                await connection.close()
            connection = None
            channel = None
            asyncio.create_task(try_to_become_leader())
            yield
            break


app = FastAPI(title="Container Management API", lifespan=lifespan)
# Global variables
storage = None
worker_ips = None
config_service_url = None

connection = None
channel = None
hostname = socket.gethostname()  # Define hostname
reply_to_queue_name = f"gateway_client_response_queue_{hostname}"


def get_storage_client() -> StorageService:
    """Get or initialize storage client"""
    global storage
    if storage is None:
        print(f"Connecting to etcd at {cp_ip}:{etcd_port}")
        # EtcdStorage constructor handles connection
        storage = EtcdStorage(host=cp_ip, port=etcd_port)
    return storage

@app.post("/api/services/deploy")
async def deploy_service(service: Service, storage: StorageService = Depends(get_storage_client)):
    """Deploy a new service to a worker node"""
    try:
        if (storage.service_exists(service.service_name)):
            raise Exception(f"Service {service.service_name} already exists")
        # Run scheduler to determine which workers to deploy to
        worker_assignments = run_scheduler(service, storage)

        # List to store all generated service instance keys
        all_service_keys = []

        # Fetch worker ips
        # if not worker_ips:
        #     worker_ips = get_worker_ips()
        print(worker_assignments)
        for worker_name, num_instances in worker_assignments.items():
            # Get existing services on this worker to determine next instance number
            # Deploy the specified number of instances to this worker
            for i in range(num_instances):
                # Start instance numbering from highest existing + 1 (or 1 if none exist)
                instance_num = i + 1

                key = f"{service.service_name}-{worker_name}-{instance_num}"
                all_service_keys.append(key)

                # Store service information in etcd
                service_instance = ServiceInstance(
                    service_name=service.service_name,
                    image_url=service.image_url,
                    number_of_replicas=service.number_of_replicas,
                    requested_resources=service.requested_resources,
                    unique_id=key,
                    status=Status.DEPLOY_REQUESTED
                )

                if worker_name not in worker_ips:
                    print(f"Warning: No IP found for worker {worker_name}")
                    continue

                storage.change_status(worker_name, key, new_status=Status.DEPLOY_REQUESTED, service_instance=service_instance)

                worker_ip = worker_ips.get(worker_name)
                print(worker_ip, node_manager_port)
                print(service_instance.model_dump())

                url = f"http://{worker_ip}:{node_manager_port}/services/deploy"
                print(url)

                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=service_instance.model_dump())
                    response.raise_for_status()
                    print(f"Deployment request sent successfully to {worker_name} for service {key}")


            # Store all service keys in /services/{service_name}
        # storage.put_instance_keys_for_service(service.service_name, all_service_keys)

        return {"status": "success", "message": f"Service {service.service_name} deployment initiated with instances:{all_service_keys}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/services/start/{service_name}")
async def start_service(service_name: str, storage: StorageService = Depends(get_storage_client)):
    """Start a deployed service"""
    try:
        # Get service keys
        print(service_name, storage)
        service_instances = storage.get_service_instances_for_service(service_name)

        if not service_instances:
            raise HTTPException(status_code=404, detail=f"Service {service_name} not found on any worker")

        # Fetch worker ips
        # if not worker_ips:
        #     worker_ips = get_worker_ips()

        # Send start command to all workers running this service
        success_count = 0
        for service_key in service_instances:
            try:
                worker_name = service_key.split('-')[1]  # Extract worker name from the key
                if worker_name not in worker_ips:
                    print(f"Warning: No IP found for worker {worker_name}")
                    continue

                # Changes status in etcd to start_req
                storage.change_status(worker_name, service_key, new_status=Status.START_REQUESTED)


                worker_ip = worker_ips[worker_name]
                url = f"http://{worker_ip}:{node_manager_port}/services/start"  # Adjust port if needed

                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=service_instances[service_key].model_dump())  # Send service_key in the request body
                    response.raise_for_status()

                success_count += 1
                print(f"Start request sent successfully to {worker_name} for service {service_key}")



            except httpx.HTTPStatusError as e:
                print(f"Error sending start request to {worker_name} for service {service_name}: {e}")
            except Exception as e:
                print(f"Error processing service {service_name} for worker {worker_name}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        return {"status": "success", "message": f"Service {service_name} start initiated on {success_count}/{len(service_instances)} workers"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/services/stop/{service_name}")
async def stop_services(service_name: str, storage: StorageService = Depends(get_storage_client)):
    """Stop a running service"""
    try:
        # Get workers running this service
        service_instances = storage.get_service_instances_for_service(service_name)

        if not service_instances:
            raise HTTPException(status_code=404, detail=f"Service {service_name} not found on any worker")

         # Fetch worker IPs
        # if not worker_ips:
        #     worker_ips = get_worker_ips()

        # Send stop command to all workers running this service
        success_count = 0
        for service_key in service_instances:
            try:
                worker_name = service_key.split('-')[1]  # Extract worker name from the key
                if worker_name not in worker_ips:
                    print(f"Warning: No IP found for worker {worker_name}")
                    continue

                # Changes status in etcd to stop_req
                storage.change_status(worker_name, service_key, new_status=Status.STOP_REQUESTED)

                worker_ip = worker_ips[worker_name]
                url = f"http://{worker_ip}:{node_manager_port}/services/stop"  # Adjust port if needed

                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=service_instances[service_key].model_dump())  # Send service_key in the request body
                    response.raise_for_status()  # Raise HTTPError for bad responses (4xx or 5xx)

                success_count += 1
                print(f"Stop request sent successfully to {worker_name} for service {service_key}")


            except httpx.HTTPStatusError as e:
                print(f"Error sending stop request to {worker_name} for service {service_name}: {e}")
            except Exception as e:
                print(f"Error processing service {service_name} for worker {worker_name}: {e}")

        return {"status": "success", "message": f"Service {service_name} stop initiated on {success_count}/{len(service_instances)} workers"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/services/reschedule_service/{service_instance_id}")
async def reschedule_service(service_instance_id: str, storage: StorageService = Depends(get_storage_client)):
    reschedule_service_instance(service_instance_id, storage)

# Helper functions
def run_scheduler(service: Service, storage: StorageService) -> Dict[str, int]:
    """
    Run the scheduler to determine which workers to deploy to.
    Args:
        service: The service to deploy
        storage: The storage service to use for getting worker information
    Returns:
        Dict[str, int]: A dictionary mapping worker names to number of instances to deploy
    """
    # Fetch worker Ips
    # if not worker_ips:
    #     worker_ips = get_worker_ips()

    # Dictionary to store worker assignments
    worker_assignments = {}

    # Dictionary to store worker resource information
    worker_resources = {}

    # Check each worker's status and get resource information
    for worker_name in worker_ips.keys():
        try:
            # Try to get current usage metrics
            current_usage_data,booked_usage_data,total_capacity_data = storage.get_node_metrics(worker_name)

            if not (current_usage_data and total_capacity_data):
                continue

            current_usage = (
                Resources.from_dict(current_usage_data)
                if isinstance(current_usage_data, dict)
                else Resources.from_dict(json.loads(current_usage_data))
            )

            booked_usage = (
                Resources.from_dict(booked_usage_data)
                if booked_usage_data and isinstance(booked_usage_data, dict)
                else Resources.from_dict(json.loads(booked_usage_data))
                if booked_usage_data
                else Resources(cpu=0, ram=0, disk=0)
            )

            total_capacity = (
                Resources.from_dict(total_capacity_data)
                if isinstance(total_capacity_data, dict)
                else Resources.from_dict(json.loads(total_capacity_data))
            )

            # Higher alpha means trusted current_usage more
            alpha = 0.5
            weighted_usage = Resources.weighted_sum(current_usage, booked_usage, alpha)
            available_resources = Resources.from_two_resources(total_capacity, weighted_usage)

            worker_resources[worker_name] = {
                "available_resources": available_resources,
                "total_capacity": total_capacity
            }

            print(f"Worker {worker_name} has available resources: {available_resources.to_json_dict()}")

        except Exception as e:
            raise Exception(f"Error checking worker {worker_name} status: {e}")

    if not worker_resources:
        raise Exception("No available workers found for deployment")

    # Get the resource requirements for each instance
    required_resources = service.requested_resources

    # Calculate how many instances each worker can handle
    max_instances_per_worker = {}
    for worker_name, resources in worker_resources.items():
        # Calculate max instances based on each resource type
        if required_resources.cpu > 0:
            max_by_cpu = int(resources["available_resources"].get_cpu / required_resources.cpu)
        else:
            max_by_cpu = float('inf')

        if required_resources.ram > 0:
            max_by_memory = int(resources["available_resources"].get_ram / required_resources.ram)
        else:
            max_by_memory = float('inf')

        if required_resources.disk > 0:
            max_by_disk = int(resources["available_resources"].get_disk / required_resources.disk)
        else:
            max_by_disk = float('inf')

        # The limiting factor is the minimum of the three
        max_instances = min(max_by_cpu, max_by_memory, max_by_disk)
        max_instances_per_worker[worker_name] = max_instances

    # Best-fit algorithm: sort workers by available capacity (ascending)
    # This places instances on workers with just enough capacity
    sorted_workers = sorted(
        worker_resources.keys(),
        key=lambda w: (
            worker_resources[w]["available_resources"].get_cpu / worker_resources[w]["total_capacity"].cpu +
            worker_resources[w]["available_resources"].get_ram / worker_resources[w]["total_capacity"].ram +
            worker_resources[w]["available_resources"].get_disk / worker_resources[w]["total_capacity"].disk
        ) / 3  # Average utilization across all resources
    )

    # Distribute instances using best-fit
    replicas_left = service.number_of_replicas

    for worker_name in sorted_workers:
        max_instances = max_instances_per_worker[worker_name]

        if max_instances <= 0:
            continue  # Skip workers that can't handle any instances

        # Assign as many instances as possible to this worker
        instances_to_assign = min(replicas_left, max_instances)

        if instances_to_assign > 0:
            worker_assignments[worker_name] = instances_to_assign
            replicas_left -= instances_to_assign

        if replicas_left <= 0:
            break

    # If we couldn't place all instances, raise an exception
    if replicas_left > 0:
        raise Exception(f"Not enough resources to deploy all {service.number_of_replicas} instances. {replicas_left} instances could not be placed.")

    print(f"Scheduled {service.number_of_replicas} instances of {service.service_name} across {len(worker_assignments)} workers using best-fit algorithm")
    return worker_assignments


@app.post("/api/user/request")
async def user_request(request: ClientRequest):
    try:
        if not channel:
            raise HTTPException(
                status_code=503, detail="Message broker connection unavailable"
            )

        data = request.model_dump()
        correlation_id = str(uuid.uuid4())

        service_name = data["serviceDetails"]["serviceName"]
        if not service_name:
            raise HTTPException(status_code=400, detail="Service name is required")
        if not data["httpRequest"]["method"]:
            raise HTTPException(status_code=400, detail="HTTP method is required")
        if not data["httpRequest"]["path"]:
            raise HTTPException(status_code=400, detail="Path is required")
        if not data["httpRequest"]["port"]:
            raise HTTPException(status_code=400, detail="Port is required")

        queue = await channel.declare_queue(service_name, durable=True)

        response_future = asyncio.Future()
        response_futures[correlation_id] = response_future

        # Publish the message to RabbitMQ
        await channel.default_exchange.publish(
            Message(
                body=json.dumps(data).encode(),
                correlation_id=correlation_id,
                reply_to=reply_to_queue_name,
            ),
            routing_key=queue.name,
        )
        print(
            f"Published message to queue {service_name} with correlation_id: {correlation_id}"
        )

        try:
            response = await asyncio.wait_for(response_future, timeout=10.0)
            # Parse the response if it's JSON
            try:
                response_data = json.loads(response)
                return {
                    "status": "success",
                    "message": "Request completed successfully",
                    "correlation_id": correlation_id,
                    "response": response_data,
                }
            except json.JSONDecodeError:
                return {
                    "status": "success",
                    "message": "Request completed successfully",
                    "correlation_id": correlation_id,
                    "response": response,
                }
        except asyncio.TimeoutError:
            # Clean up the future if we timeout
            if correlation_id in response_futures:
                del response_futures[correlation_id]
            return {
                "status": "timeout",
                "message": "Request was sent but no response received within timeout period",
                "correlation_id": correlation_id,
            }

    except Exception as e:
        print("Error while handling user request")
        return {"status": "error", "message": str(e)}


# Startup stuff
ELECTION_KEY = "/election/api_gateway"
LEASE_TTL = 20  # seconds

heartbeat_task = None

NODE_ID = str(uuid.uuid4())

async def try_to_become_leader():
    storage = get_storage_client()

    lease = storage.lease(LEASE_TTL)
    # Try to acquire the leader key
    success = storage.put_if_not_exists(ELECTION_KEY, NODE_ID, lease)
    
    if success:
        print(f"[{NODE_ID}] This API gateway instance is the leader for heartbeat monitoring")
        # Start a thread to keep the lease alive
        keep_alive = threading.Thread(target=keep_lease_alive, args=(lease,))
        keep_alive.daemon = True
        keep_alive.start()

        global heartbeat_task
        heartbeat_task = asyncio.create_task(loop_through_heartbeats())
        # Create a new event loop for the heartbeat monitoring
    else:
        print(f"[{NODE_ID}] This API gateway instance is not the leader for heartbeat monitoring")
        asyncio.create_task(watch_for_leader_changes())

def keep_lease_alive(lease):
    print(f"[{NODE_ID}] Starting lease alive loop")
    """Keep refreshing the lease to maintain leadership."""
    try:
        for ka in lease.refresh():
            time.sleep(1)
    except Exception as e:
        print(f"[{NODE_ID}] ❌ Lost leadership due to error: {e}")

async def watch_for_leader_changes():
    """Watch the election key and retry if the current leader disappears."""
    events_iterator, cancel = storage.watch(ELECTION_KEY)
    for event in events_iterator:
        if event.event_type == 'DELETE':
            print(f"[{NODE_ID}] 🔁 Leader key deleted. Trying to become leader...")
            cancel()
            asyncio.create_task(try_to_become_leader())
            break
        elif event.event_type == 'PUT':
            print(f"[{NODE_ID}] 👀 New leader is {event.value.decode('utf-8')}")

import traceback
async def loop_through_heartbeats():
    print(f"[{NODE_ID}] Starting heartbeat loop")
    while True:
        try:
            print (f"Checking heartbeats")
            # Get list of disconnected nodes
            dead_nodes = storage.get_dead_nodes()
            overloaded_nodes = storage.get_overloaded_nodes()
            print (f"Dead nodes: {dead_nodes}")
            print (f"Overloaded nodes: {overloaded_nodes}")

            # Reschedule services from dead nodes
            await reschedule_dead_nodes(dead_nodes, storage)

            # Reschedule services from overloaded nodes
            await reschedule_overloaded_nodes(overloaded_nodes, storage)
        except Exception as e:
            print(f"Error in heartbeat loop: {e}")
            traceback.print_exc()

        # Sleep to avoid constant checking
        await asyncio.sleep(20)  # Check every 30 seconds

async def reschedule_dead_nodes(dead_nodes: List[str], storage: StorageService) -> Dict:
    for dead_node in dead_nodes:
        service_instances = storage.get_service_instances_on_worker(dead_node)
        print(f"services instance: {service_instances}")
        if service_instances:
            print(f"Dead node {dead_node} detected. Rescheduling services: {service_instances}")
            for service_instance_data in service_instances:
                service_instance = ServiceInstance.from_dict(service_instance_data)
                await reschedule_service_instance(service_instance, storage)

async def reschedule_overloaded_nodes(overloaded_nodes: List[str], storage: StorageService) -> Dict:
    for overloaded_node in overloaded_nodes:
        service_instances = storage.get_service_instances_on_worker(overloaded_node)
        if service_instances:
            print(f"Overloaded node {overloaded_node} detected. Rescheduling services: {service_instances}")
            service_instance = ServiceInstance.from_dict(service_instances[0])
            await reschedule_service_instance(service_instance, storage)


async def reschedule_service_instance(service_instance: ServiceInstance, storage: StorageService):
    worker_assignments = run_scheduler(service_instance.get_service(), storage)
    worker_name = list(worker_assignments.keys())[0]
    worker_ip = worker_ips.get(worker_name)
    url = f"http://{worker_ip}:{node_manager_port}/services/reschedule"

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=service_instance.model_dump())
        response.raise_for_status()
        print(f"Deployment request sent successfully to {worker_name} for service {service_instance.unique_id}")
    return {"status": "success", "message": f"Service {service_instance.unique_id} rescheduled to {worker_name}"}


if __name__ == "__main__":
    host = os.environ.get("HOST")
    port = int(os.environ.get("PORT"))

    cp_ip = os.environ.get("CP_IP")

    # Hardcoded IP and port for config service
    config_service_port = "8002"
    config_service_url = f"http://{cp_ip}:{config_service_port}"

    # Get configuration from config service
    response = httpx.get(config_service_url + "/getConfiguration")
    response.raise_for_status()
    config = response.json()

    etcd_port = config["service_to_port"]["etcd"]
    node_manager_port = config["service_to_port"]["node_manager"]
    worker_ips = {worker["name"]: worker["ip"] for worker in config["workers"]}
    print(worker_ips)

    # Start the server
    print(f"Starting server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
