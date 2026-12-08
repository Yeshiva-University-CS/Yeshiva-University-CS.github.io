from fastapi import FastAPI, HTTPException, Body
import uvicorn
from pydantic import BaseModel
from typing import Dict, Any, Optional
import json

from models.service_instance import ServiceInstance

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
async def deploy_pod(instance: ServiceInstance,request: Dict[str, Any] = Body(...)):
    """Mock endpoint for deploying a pod"""
    print(f"[MOCK PM] Received deploy request for pod: {instance.get_unique_id}")
    print(f"[MOCK PM] Request body: {json.dumps(request, indent=2)}")
    
    # Store the pod information
    pods[instance.get_unique_id] = {
        "status": "deployed",
        "config": request
    }
    
    return {
        "status": "success",
        "message": f"Pod {instance.get_unique_id} deployed successfully",
    }

@app.post("/start")
async def start_pod(instance: ServiceInstance, request: Dict[str, Any] = Body(...)):
    """Mock endpoint for starting a pod"""
    unique_id = instance.get_unique_id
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
        "message": f"Pod {unique_id} started successfully"
    }

@app.post("/stop")
async def stop_pod(instance: ServiceInstance, request: Dict[str, Any] = Body(...)):
    """Mock endpoint for stopping a pod"""
    unique_id = instance.get_unique_id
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
        "message": f"Pod {unique_id} stopped successfully"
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
    print("Starting Mock Pod Manager on http://localhost:8000")
    print("This mock service implements the same endpoints expected by node_manager.py")
    uvicorn.run(app, host="127.0.0.1", port=8000)
