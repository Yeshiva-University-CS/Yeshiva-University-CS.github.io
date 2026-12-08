from pydantic import Field
from datetime import datetime
from .resources import Resources

class NodeUsage(Resources):
    heartbeat: int #datetime = Field(default_factory=datetime.now)
    
    # Getter for heartbeat
    @property
    def get_heartbeat(self) -> int:
        return self.heartbeat

# Example usage
if __name__ == '__main__':
    node_data = {
        "resource_usage": {
            "cpu": 30,
            "ram": 60,
            "disk": 40
        },
        "heartbeat": "1033"
    }
    
    node_usage = NodeUsage.from_dict(node_data)
    print("Node Usage Resources:", node_usage.get_resource_usage)
    print("Node Heartbeat:", node_usage.get_heartbeat)
    print("Node JSON:", node_usage.to_json_dict())
