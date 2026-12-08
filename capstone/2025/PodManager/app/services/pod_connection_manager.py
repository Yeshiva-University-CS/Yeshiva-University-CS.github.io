from fastapi import WebSocket
import asyncio
from app.utils.logger import logger

# TODO: Make this a singleton
class PodConnectionManager:
    def __init__(self):
        self.connections: dict[str, WebSocket] = {}
        self.connection_events: dict[str, asyncio.Event] = {}

    async def connect(self, pod_id: str, websocket: WebSocket):
        await websocket.accept()
        self.connections[pod_id] = websocket
        if pod_id not in self.connection_events:
            self.connection_events[pod_id] = asyncio.Event()
        self.connection_events[pod_id].set()
        logger.info(f"Pod {pod_id} connected")

    def disconnect(self, pod_id: str):
        if pod_id in self.connections:
            del self.connections[pod_id]
            logger.info(f"Pod {pod_id} disconnected")
        if pod_id in self.connection_events:
            logger.info(f"Clearing connection event for pod {pod_id}")
            del self.connection_events[pod_id]

    async def send_to_pod(self, pod_id: str, message: str):
        if pod_id in self.connections:
            await self.connections[pod_id].send_text(message)
            logger.debug(f"Message sent to pod {pod_id}")
        else:
            logger.error(f"Pod {pod_id} not connected")
            raise Exception(f"Pod {pod_id} not connected")

    async def send_to_all_pods(self, message: str):
        logger.info(f"Sending message to all pods")
        for pod_id in self.connections:
            await self.send_to_pod(pod_id, message)

    def is_connected(self, pod_id: str) -> bool:
        return pod_id in self.connections

    async def wait_for_connection(self, pod_id: str, timeout: float = 10.0):
        if pod_id not in self.connection_events:
            logger.info(f"Creating new connection event for pod {pod_id}")
            self.connection_events[pod_id] = asyncio.Event()
        try:
            logger.info(f"Waiting for pod {pod_id} to connect (timeout: {timeout}s)")
            await asyncio.wait_for(self.connection_events[pod_id].wait(), timeout=timeout)
            logger.info(f"Pod {pod_id} connected successfully")
        except asyncio.TimeoutError:
            logger.error(f"Pod {pod_id} did not connect within {timeout} seconds")
            raise TimeoutError(f"Pod {pod_id} did not connect within {timeout} seconds")
        
pod_connection_manager_instance = PodConnectionManager()
