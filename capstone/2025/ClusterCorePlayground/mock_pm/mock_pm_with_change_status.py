from fastapi import FastAPI, HTTPException, Body
import uvicorn
from pydantic import BaseModel
from typing import Dict, Any, Optional
import json

from models.service_instance import ServiceInstance

# Default Node Manager URL (will be overridden by command-line args)
NODE_MANAGER_URL = "http://localhost:8001"

# Create FastAPI app
app = FastAPI(title="Mock Pod Manager API")

# Simple in-memory storage for deployed pods
pods = {}


class PodRequest(BaseModel):
    """Generic model to capture any pod-related request"""
    unique_id: Optional[str] = None

    # Allow any additional fields
    class Config:
        extra = "allow"


@app.post("/deploy")
async def deploy_pod(instance: ServiceInstance, request: Dict[str, Any] = Body(...)):
    """Mock endpoint for deploying a pod"""
    unique_id = instance.unique_id
    print(f"[MOCK PM] Received deploy request for pod: {unique_id}")
    print(f"[MOCK PM] Request body: {json.dumps(request, indent=2)}")

    # Store the pod information
    pods[unique_id] = {
        "status": "deployed",
        "config": request
    }

    return {
        "status": "success",
        "message": f"Pod {unique_id} deployed successfully",
        "pod_id": unique_id
    }


@app.post("/start")
async def start_pod(instance: ServiceInstance, request: Dict[str, Any] = Body(...)):
    """Mock endpoint for starting a pod"""
    unique_id = instance.unique_id
    print(f"[MOCK PM] Received start request for pod: {unique_id}")
    print(f"[MOCK PM] Request body: {json.dumps(request, indent=2)}")

    # Check if pod exists
    if unique_id not in pods:
        print(f"[MOCK PM] Pod {unique_id} not found")
        raise HTTPException(status_code=404, detail=f"Pod {unique_id} not found")

    # Update pod status
    pods[unique_id]["status"] = "started"

    return {
        "status": "success",
        "message": f"Pod {unique_id} started successfully",
        "pod_id": unique_id
    }


@app.post("/stop")
async def stop_pod(instance: ServiceInstance, request: Dict[str, Any] = Body(...)):
    """Mock endpoint for stopping a pod"""
    unique_id = instance.unique_id
    print(f"[MOCK PM] Received stop request for pod: {unique_id}")
    print(f"[MOCK PM] Request body: {json.dumps(request, indent=2)}")

    # Check if pod exists
    if unique_id not in pods:
        print(f"[MOCK PM] Pod {unique_id} not found")
        raise HTTPException(status_code=404, detail=f"Pod {unique_id} not found")

    # Update pod status
    pods[unique_id]["status"] = "stopped"

    return {
        "status": "success",
        "message": f"Pod {unique_id} stopped successfully",
        "pod_id": unique_id
    }


@app.get("/pods")
async def list_pods():
    """List all pods and their status"""
    return {
        "status": "success",
        "pods": pods
    }


@app.get("/pods/{unique_id}")
async def get_pod(unique_id: str):
    """Get information about a specific pod"""
    if unique_id not in pods:
        raise HTTPException(status_code=404, detail=f"Pod {unique_id} not found")

    return {
        "status": "success",
        "pod": pods[unique_id]
    }


if __name__ == "__main__":
    import argparse
    import os

    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="Mock Pod Manager with Status Change")
    parser.add_argument("--host", type=str, default=os.environ.get("HOST", "0.0.0.0"), help="Host to bind to")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)), help="Port to bind to")
    parser.add_argument("--node-manager-url", type=str, default=os.environ.get("NODE_MANAGER_URL", "http://localhost:8001"), help="URL of the Node Manager")
    args = parser.parse_args()

    # Set the Node Manager URL
    global NODE_MANAGER_URL
    NODE_MANAGER_URL = args.node_manager_url

    print(f"Starting Mock Pod Manager on {args.host}:{args.port}")
    print(f"Node Manager URL: {NODE_MANAGER_URL}")
    uvicorn.run(app, host=args.host, port=args.port)
