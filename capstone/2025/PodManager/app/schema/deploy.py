from pydantic import BaseModel
from enum import Enum
from datetime import datetime

class Resources(BaseModel):
    cpu: int
    ram: int
    disk: int

class Status(str, Enum):
    DEPLOY_REQUESTED = "deploy_requested"
    DEPLOYED = "deployed"
    DEPLOYMENT_FAILED = "deployment_failed"
    START_REQUESTED = "start_requested"
    STARTED = "started"
    STOP_REQUESTED = "stop_requested"
    STOPPED = "stopped"

class DeployRequest(BaseModel):
    unique_id: str
    status: Status
    service_name: str
    image_url: str
    number_of_replicas: int
    requested_resources: Resources

class DeployResponse(BaseModel):
    unique_id: str
    status: Status
    service_name: str
    created_at: datetime

class Message(BaseModel):
    type: str
    data: dict

class DeployData(BaseModel):
    image_url: str
    resources: Resources

class DeployMessage(Message):
    type: str = "deploy"
    data: DeployData

class StatusChangeRequest(BaseModel):
    unique_id: str
    old_status: Status
    new_status: Status
