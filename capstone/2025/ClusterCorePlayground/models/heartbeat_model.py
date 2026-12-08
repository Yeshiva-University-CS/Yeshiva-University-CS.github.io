"""
heartbeat_model.py

This module defines the HeartbeatModel used to represent the heartbeat data 
sent by worker nodes. It aggregates overall node usage metrics.
"""

from pydantic import BaseModel
from typing import Dict, Any

from models.resources import Resources

class HeartbeatModel(BaseModel):
    node_id: str
    current_usage: Resources
    # Removing service_usage since we don't have ServiceInstanceUsage model

    @property
    def get_node_id(self) -> str:
        return self.node_id

    @property
    def get_current_usage(self) -> Resources:
        return self.current_usage

    def to_json_dict(self) -> dict:
        """
        Convert the HeartbeatModel into a JSON-ready dictionary.
        """
        return self.dict()

    @classmethod
    def from_dict(cls, data: dict) -> "HeartbeatModel":
        """
        Create a HeartbeatModel instance from a dictionary.
        """
        return cls(**data)
