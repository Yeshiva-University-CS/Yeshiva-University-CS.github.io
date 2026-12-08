import asyncio
import os
from container_manager import ContainerManager
from websocket_client import WebSocketClient
from rabbitmq_service import RabbitMQConsumer
from logger import Logger

async def main():
    # Initialize logger
    log_level = os.environ.get("LOG_LEVEL", "INFO")
    
    # Convert string log level to logging constant
    level_map = {
        "DEBUG": Logger.DEBUG,
        "INFO": Logger.INFO,
        "WARNING": Logger.WARNING,
        "ERROR": Logger.ERROR,
        "CRITICAL": Logger.CRITICAL
    }
    numeric_level = level_map.get(log_level.upper(), Logger.INFO)
    
    # Create logger instance (console-only)
    logger = Logger(log_level=numeric_level)
    logger.info("Starting Pod application")

    container_manager = ContainerManager(
        network_name=os.environ.get("DOCKER_NETWORK", "bridge")
    )

    pod_id = os.environ.get("POD_ID")
    pod_manager_ip = os.environ.get("POD_MANAGER_IP", "pod-manager")
    ws_server_port = os.environ.get("WS_SERVER_PORT", "8000")
    logger.info(f"Connecting to WebSocket server at {pod_manager_ip}:{ws_server_port} with pod_id {pod_id}")
    ws_client = WebSocketClient(
        pod_id=pod_id,
        pod_manager_ip=pod_manager_ip,
        ws_server_port=ws_server_port,
        container_manager=container_manager
    )

    queue_name = os.environ.get("QUEUE_NAME", "task_queue")
    logger.info(f"Setting up RabbitMQ consumer for queue: {queue_name}")
    rabbitmq_consumer = RabbitMQConsumer(
        queue_name=queue_name
    )

    logger.info("Starting WebSocket client and RabbitMQ consumer tasks")
    ws_task = asyncio.create_task(ws_client.run())
    rabbitmq_task = asyncio.create_task(rabbitmq_consumer.run())

    try:
        await asyncio.gather(ws_task, rabbitmq_task)
    except Exception as e:
        logger.error(f"Error in main loop: {e}", exc_info=True)

if __name__ == "__main__":
    asyncio.run(main())
