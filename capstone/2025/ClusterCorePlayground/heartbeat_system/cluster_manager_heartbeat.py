import argparse
import os
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, HTTPException

# Import the correct model from models
from models.heartbeat_model import HeartbeatModel

# Import the storage wrapper from the storage folder
from models.resources import Resources
from storage_interface.storage_service_wrapper import EtcdStorage, StorageFactory, StorageService

app = FastAPI()

# Timeout in seconds after which a node is considered dead
HEARTBEAT_TIMEOUT = 30

# In-memory registry for heartbeat data:
# { worker_id: { "last_seen": datetime, "heartbeat": HeartbeatModel, "status": "healthy"/"not connected" } }
heartbeats: Dict[str, Dict[str, Any]] = {}

storage: StorageService = None

def connect_to_storage(storage_type: str, cp_ip: str, etcd_port: int, max_retries=30, retry_delay=5):
    """
    Connect to the storage service with retry logic.
    
    Args:
        storage_type: Type of storage ('etcd' or 'test')
        cp_ip: Control plane IP or hostname
        etcd_port: etcd port
        max_retries: Maximum number of connection attempts
        retry_delay: Delay between retries in seconds
    """
    global storage
    
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Connecting to etcd at {cp_ip}:{etcd_port} (attempt {attempt}/{max_retries})")
            storage = EtcdStorage(host=cp_ip, port=etcd_port)
            
            # Test the connection by making a simple request
            storage.get("/test-key")
            
            print(f"Successfully connected to etcd at {cp_ip}:{etcd_port}")
            return
        except Exception as e:
            print(f"Failed to connect to etcd: {e}")
            if attempt < max_retries:
                print(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                print(f"Failed to connect after {max_retries} attempts. Giving up.")
                raise

def store_heartbeat_in_etcd(heartbeat: HeartbeatModel):
    """
    Store the node's resource usage and status into etcd.
    Expected structure:
      /nodes/<node_id>/node_metrics/current_usage -> current usage data
      /nodes/<node_id>/node_metrics/specs -> total capacity data
      /nodes/<node_id>/status -> node status (HEALTHY/DISCONNECTED)
      /nodeMetrics/<node_id>/last_heartbeat -> timestamp
    """
    node_id = heartbeat.get_node_id

    # Store current usage at the correct path
    storage.put(f"/nodes/{node_id}/node_metrics/current_usage", heartbeat.get_current_usage.to_json_dict())

    # Store last heartbeat timestamp
    storage.put(f"/nodeMetrics/{node_id}/last_heartbeat", str(int(time.time() * 1000)))

    # Update node status
    storage.put(f"/nodes/{node_id}/status", "HEALTHY")

@app.post("/heartbeat")
def receive_heartbeat(data: dict):
    """
    Receives resource usage data from a worker node and creates a HeartbeatModel.
    Expected payload:
    {
        "node_id": str,
        "current_usage": {
            "cpu": int,
            "ram": int,
            "disk": int
        }
    }
    """
    try:
        node_id = data["node_id"]
        current_time = int(time.time() * 1000)  # Current time in milliseconds
        current_usage = Resources(
            **data["current_usage"],
        )

        heartbeat = HeartbeatModel(
            node_id=node_id,
            current_usage=current_usage
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid heartbeat data: {e}")

    now = datetime.utcnow()

    # If we receive a heartbeat, the node is alive regardless of previous state
    heartbeats[node_id] = {
        "last_seen": now,
        "heartbeat": heartbeat,
        "status": "HEALTHY"  # Standardizing on uppercase status
    }

    # Store in etcd and update node status
    store_heartbeat_in_etcd(heartbeat)

    return {"message": f"Heartbeat received from {node_id} at {now.isoformat()}"}

def evaluate_heartbeats():
    """
    Iterates over the in-memory registry and marks nodes as disconnected if no heartbeat
    has been received within HEARTBEAT_TIMEOUT seconds.
    """
    now = datetime.utcnow()
    for worker_id, record in heartbeats.items():
        last_seen = record.get("last_seen")
        if last_seen and (now - last_seen).total_seconds() > HEARTBEAT_TIMEOUT:
            record["status"] = "DISCONNECTED"
            storage.put(f"/nodes/{worker_id}/status", "DISCONNECTED")
            # Instead of just updating status, mark the node as dead
            storage.mark_node_dead(worker_id)
        else:
            record["status"] = "HEALTHY"
            storage.put(f"/nodes/{worker_id}/status", "HEALTHY")

@app.get("/workers/alive")
def get_alive_workers():
    """Get all workers that are currently healthy."""
    evaluate_heartbeats()
    alive = {wid: rec for wid, rec in heartbeats.items() if rec["status"] == "HEALTHY"}
    return {"alive_workers": alive}

@app.get("/workers/dead")
def get_dead_workers():
    """Get all workers that are currently disconnected."""
    evaluate_heartbeats()
    dead = {wid: rec for wid, rec in heartbeats.items() if rec["status"] == "DISCONNECTED"}
    return {"dead_workers": dead}

@app.post("/workers/mark-dead")
def mark_worker_dead(worker_id: str):
    """
    Manually mark a worker node as dead and remove its data from etcd.
    """
    if worker_id not in heartbeats:
        raise HTTPException(status_code=404, detail=f"Worker {worker_id} not found")

    # Update both etcd and in-memory status
    if storage.mark_node_dead(worker_id):
        heartbeats[worker_id]["status"] = "DISCONNECTED"
        heartbeats[worker_id]["last_seen"] = datetime.utcnow() - timedelta(seconds=HEARTBEAT_TIMEOUT + 1)
        return {"message": f"Worker {worker_id} marked as dead"}
    else:
        raise HTTPException(status_code=500, detail="Failed to mark node as dead")

def heartbeat_monitor_loop():
    """
    Background thread that periodically evaluates node heartbeats.
    """
    while True:
        evaluate_heartbeats()
        # time.sleep(HEARTBEAT_TIMEOUT / 2)
        time.sleep(5)

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 80003))
    storage_type = os.environ.get("STORAGE", "etcd")

    # Use the VIP for etcd connections
    cp_ip = os.environ.get("CP_IP", "localhost")
    etcd_port = 2379

    print(f"Using control plane IP: {cp_ip} for etcd connection")
    connect_to_storage(storage_type, cp_ip, etcd_port)
    threading.Thread(target=heartbeat_monitor_loop, daemon=True).start()

    print(f"Starting server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)

