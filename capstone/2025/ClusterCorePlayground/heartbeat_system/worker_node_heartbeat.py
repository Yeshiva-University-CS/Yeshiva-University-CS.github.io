import argparse
import time
import threading
import requests
import os
from fastapi import FastAPI, HTTPException
import uvicorn
from typing import Dict, Any
import psutil

# Import the Resources model from models/resources.py
from models.resources import Resources

app = FastAPI()
CLUSTER_MANAGER_URL = None  # Will be set from environment variable
WORKER_ID = None            # Will be set from environment variable
control_plane_ip = None     # Will be set from environment variable

# Global dictionary to store pod usage data.
pod_usage_data: Dict[str, Dict[str, Any]] = {}

@app.post("/pod-usage")
def receive_pod_usage(payload: Dict[str, Any]):
    """
    Endpoint for pods to post their resource usage.
    Expected JSON payload:
    {
      "pod_id": "pod1",
      "resources": { "cpu": <int>, "ram": <int>, "disk": <int> }
    }
    """
    try:
        pod_id = payload["pod_id"]
        resources_payload = payload["resources"]
    except KeyError as e:
        raise HTTPException(status_code=400, detail=f"Missing key: {e}")

    try:
        # Convert the posted dictionary to a Resources object
        resources_obj = Resources.from_dict(resources_payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid resources data: {e}")

    # Save the pod usage as a JSON-ready dictionary
    pod_usage_data[pod_id] = resources_obj.to_json_dict()
    print(f"Updated usage for pod '{pod_id}': {pod_usage_data[pod_id]}")
    return {"message": f"Pod usage updated for {pod_id}"}

def get_system_specs() -> Resources:
    """Get the total system specifications."""
    cpu_cores = psutil.cpu_count()
    total_ram = psutil.virtual_memory().total // (1024 * 1024)  # MB
    total_disk = psutil.disk_usage('/').total // (1024 * 1024)  # MB

    return Resources(
        cpu=cpu_cores,
        ram=total_ram,
        disk=total_disk
    )

def measure_node_resources() -> Resources:
    """
    Retrieve the node's current resource usage by measuring actual system metrics.
    Returns a Resources object with the current CPU, RAM, and disk usage.
    CPU is in cores, RAM and disk are in GB.
    """
    try:
        # CPU: Get CPU usage in cores
        # Get per-CPU percentages and calculate how many cores are being used
        per_cpu_percent = psutil.cpu_percent(interval=0.5, percpu=True)
        cpu_usage = sum(percent / 100.0 for percent in per_cpu_percent)
        cpu_usage_int = int(cpu_usage)  # Convert to integer
        
        # RAM: Get used memory in GB
        mem = psutil.virtual_memory()
        ram_usage_int = int(mem.used / (1024 ** 3))  # Convert bytes to GB as integer
        
        # Disk: Get used disk space in GB
        disk = psutil.disk_usage('/')
        disk_usage_int = int(disk.used / (1024 ** 3))  # Convert bytes to GB as integer
        
        # Debug output
        print(f"CPU: {cpu_usage_int} cores used (from {per_cpu_percent})")
        print(f"RAM: {ram_usage_int} GB used ({mem.percent}% of {int(mem.total/(1024**3))}GB)")
        print(f"Disk: {disk_usage_int} GB used ({disk.percent}% of {int(disk.total/(1024**3))}GB)")
        
        # Create Resources object with integer values
        usage = Resources(
            cpu=cpu_usage_int,
            ram=ram_usage_int,
            disk=disk_usage_int
        )
        
        return usage
        
    except Exception as e:
        print(f"Error measuring system resources: {e}")
        import traceback
        traceback.print_exc()
        
        # Return zero values as fallback
        return Resources(cpu=0, ram=0, disk=0)

def aggregate_heartbeat_payload() -> Dict[str, Any]:
    """
    Aggregate the node's resource usage and pod usage data into a heartbeat payload.
    The payload is structured as:
      {
          "node_id": <worker id>,
          "current_usage": {
              "cpu": <int>,
              "ram": <int>,
              "disk": <int>
          }
      }
    """
    node_resources = measure_node_resources()
    heartbeat_payload = {
        "node_id": WORKER_ID,
        "current_usage": {
            "cpu": node_resources.cpu,  # Changed from get_cpu to cpu
            "ram": node_resources.ram,  # Changed from get_ram to ram
            "disk": node_resources.disk  # Changed from get_disk to disk
        }
    }
    return heartbeat_payload

def send_heartbeat():
    """
    Send the aggregated heartbeat payload to the cluster manager's /heartbeat endpoint.
    """
    if not CLUSTER_MANAGER_URL:
        print("Cluster Manager URL not configured.")
        return

    # Use port 80 for the control plane inside Docker
    heartbeat_url = f"http://{control_plane_ip}/heartbeat"
    print(f"Sending heartbeat to {heartbeat_url}")

    try:
        payload = aggregate_heartbeat_payload()
        print(f"Sending payload: {payload}")
        response = requests.post(heartbeat_url, json=payload)
        print(f"Heartbeat sent from {WORKER_ID}; response status: {response.status_code}")
        print(f"Response content: {response.text}")
    except Exception as e:
        print(f"Error sending heartbeat: {e}")
        import traceback
        traceback.print_exc()

def heartbeat_loop(interval: int = 5):
    """
    Periodically send a heartbeat every `interval` seconds.
    """
    while True:
        send_heartbeat()
        time.sleep(interval)

@app.get("/trigger-heartbeat")
def trigger_heartbeat_endpoint():
    """
    Endpoint to manually trigger a heartbeat for testing.
    """
    send_heartbeat()
    return {"message": f"Heartbeat triggered for {WORKER_ID}"}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Worker Node Heartbeat Service")
    parser.add_argument("--test-port", type=int, default=80,
                        help="Port override for local testing only. In production, always uses 8003")
    args = parser.parse_args()

    # Get environment variables similar to node_manager.py
    control_plane_ip = os.environ.get("ControlPlaneIP")
    WORKER_ID = os.environ.get("WorkerName")

    if not control_plane_ip:
        control_plane_ip = "host.docker.internal"
        print(f"ControlPlaneIP not set, using default: {control_plane_ip}")

    if not WORKER_ID:
        WORKER_ID = "unknown-worker"
        print(f"WorkerName not set, using default: {WORKER_ID}")

    print(f"Worker ID: {WORKER_ID}")
    print(f"Control Plane IP: {control_plane_ip}")

    # Set the cluster manager URL (just for backward compatibility)
    CLUSTER_MANAGER_URL = f"http://{control_plane_ip}:8003"
    print(f"Cluster Manager URL: {CLUSTER_MANAGER_URL}")

    # Start the heartbeat loop in a background thread.
    threading.Thread(target=heartbeat_loop, daemon=True).start()

    uvicorn.run(app, host="0.0.0.0", port=args.test_port)
