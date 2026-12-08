from fastapi import APIRouter, BackgroundTasks, WebSocket, WebSocketDisconnect
from app.schema.deploy import DeployRequest, DeployResponse, Status
from datetime import datetime, timezone
from app.services.pod_connection_manager import pod_connection_manager_instance
from typing import Annotated
from fastapi import Depends
from app.services.pod_factory import get_pod_factory, PodFactory
from app.services.pod_service import get_pod_service, PodService
import docker
import asyncio
import json
from app.utils.logger import logger
router = APIRouter()
import requests

MAX_RECONNECTION_ATTEMPTS = 5
INITIAL_RETRY_DELAY = 1  # seconds


async def handle_pod_disconnection(pod_id: str, pod_service: PodService):
    """Handle pod disconnection with exponential backoff reconnection strategy."""
    pod_connection_manager_instance.disconnect(pod_id)
    retry_delay = INITIAL_RETRY_DELAY
    attempts = 0

    # Get pod information to access container details if needed
    pod = pod_service.get_pod(pod_id)
    if not pod:
        logger.error(f"Pod {pod_id} not found in database, cannot attempt reconnection")
        return

    while attempts < MAX_RECONNECTION_ATTEMPTS:
        logger.info(
            f"Attempting to reconnect to pod {pod_id}, attempt {attempts+1}/{MAX_RECONNECTION_ATTEMPTS}"
        )

        # Wait with exponential backoff before attempting to reconnect
        await asyncio.sleep(retry_delay)
        retry_delay *= 2  # Exponential backoff
        attempts += 1

        # Check if the pod has reconnected on its own
        if pod_connection_manager_instance.is_connected(pod_id):
            logger.info(f"Pod {pod_id} has reconnected during backoff period")
            return

    # If we get here, reconnection attempts have failed
    logger.warning(f"Failed to reconnect to pod {pod_id} after {attempts} attempts")

    # Check if the client container is still running and stop it if it is
    try:
        # Initialize Docker client
        docker_client = docker.from_env()

        # Check if client container is running and stop it if needed
        logger.info(
            f"Checking if client container {pod.client_container_name} is running for pod {pod_id}"
        )
        if pod.client_container_name:
            logger.debug(f"Checking client container {pod.client_container_name} for pod {pod_id}")
            try:
                container = await asyncio.to_thread(docker_client.containers.get, pod.client_container_name)
                if container.status in ["running", "created", "restarting"]:
                    logger.info(
                        f"Stopping client container {pod.client_container_name} for pod {pod_id}"
                    )
                    await asyncio.to_thread(container.stop, timeout=10)  # Give container up to 10 seconds to stop
                    logger.info(f"Container {pod.client_container_name} stopped successfully")
            except docker.errors.NotFound:
                logger.warning(
                    f"Client container {pod.client_container_name} not found, may already be removed"
                )
            except Exception as e:
                logger.error(f"Error stopping client container: {str(e)}")
        else:
            logger.warning(
                f"No client container name provided for pod {pod_id}, skipping client container check"
            )


        most_recent_status = pod.status
        logger.info(f"Most recent status for pod {pod_id}: {most_recent_status}")
        # change pod status to stopped
        logger.info(f"Updating pod {pod_id} status to stopped")
        pod_service.update_pod(pod_id, status="stopped")
        logger.info(f"Pod {pod_id} status updated to stopped successfully")

        resources = pod.resources
        if isinstance(resources, str):
            try:
                resources = json.loads(resources)
            except json.JSONDecodeError:
                logger.error(f"Failed to parse resources JSON: {pod.resources}")

        # Hit the endpoint http://node-manager:80/services/reschedule
        # Use requests to try to send a POST request to the endpoint
        payload = {
            "unique_id": pod.id,
            "status": most_recent_status,
            "service_name": pod.service_name,
            "image_url": pod.client_image_url,
            "number_of_replicas": pod.number_of_replicas,
            "requested_resources": resources,
        }
        status_url = f"http://node-manager:80/services/reschedule"
        logger.info(f"Sending reschedule request to node manager: {status_url}")
        logger.info(f"Payload: {payload}")
        try:
            response = await asyncio.to_thread(
                requests.post, status_url, json=payload
            )
            if response.status_code == 200:
                logger.info(f"Reschedule request sent successfully: {response.json()}")
            else:
                logger.error(
                    f"Failed to send reschedule request: {response.status_code} - {response.text}"
                )
        except requests.exceptions.ConnectionError as e:
            logger.warning(
                f"Could not connect to the node manager: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Error sending reschedule request to node manager: {str(e)}")

    except Exception as e:
        logger.error(f"Error in cleanup after failed reconnection: {str(e)}")


@router.post("/deploy")
async def deploy(
    deploy_request: DeployRequest,
    background_tasks: BackgroundTasks,
    pod_factory: Annotated[PodFactory, Depends(get_pod_factory)],
) -> DeployResponse:
    logger.info(f"Deploying pod {deploy_request.unique_id} for service {deploy_request.service_name}")
    background_tasks.add_task(
        pod_factory.create_pod,
        unique_id=deploy_request.unique_id,
        service_name=deploy_request.service_name,
        image_url=deploy_request.image_url,
        number_of_replicas=deploy_request.number_of_replicas,
        resources=deploy_request.requested_resources,
    )

    return DeployResponse(
        unique_id=deploy_request.unique_id,
        status=Status.DEPLOY_REQUESTED,
        service_name=deploy_request.service_name,
        created_at=datetime.now(timezone.utc),
    )


@router.websocket("/ws/{pod_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    pod_id: str,
    pod_service: Annotated[PodService, Depends(get_pod_service)]
):
    await pod_connection_manager_instance.connect(pod_id, websocket)
    # Check if the pod exists in the database
    pod = pod_service.check_pod_exists(pod_id)
    # If pod exists send a message to the pod with the client container name
    if pod:
        message = {
            "type": "connect",
            "data": {
                "client_container_name": pod.client_container_name,
                "image_url": pod.client_image_url,
            },
        }
        await pod_connection_manager_instance.send_to_pod(pod_id, json.dumps(message))
        logger.info(f"Connected to pod {pod_id}, sent message: {message}")
    try:
        while True:
            response = await websocket.receive_text()
            # logger.debug(f"Received message: {response}")
            data = json.loads(response)
            # Example messages being received:
            # {"type": "status", "data": {"status": "created", "message": <"The container is created">}}
            # {"type": "status", "data": {"status": "running", "message": <"The container is running">}}
            # {"type": "status", "data": {"status": "stopped", "message": <"The container is stopped">}}
            # {"type": "status", "data": {"status": "restarting", "message": <"The container is restarting">}}
            # {"type": "status", "data": {"status": "deploying", "message": <"The container is being deployed">}}
            # {"type": "status", "data": {"status": "error", "message": <"The container failed to start">}}
            # {"type": "metrics", "data": {....}
            if data["type"] == "metrics":
                """
                example body:
                {'service_name': 'pappi', 'cpu_percent': 0.28, 'total_ram_gb': 7.65, 'used_ram_gb': 0.02}
                """
                logger.info(f"Received metrics for pod {pod_id}: {data}")
                service_name = data["data"]["metrics"]["service_name"]
                cpu_percent = data["data"]["metrics"]["cpu_percent"]
                total_ram_gb = data["data"]["metrics"]["total_ram_gb"]
                used_ram_gb = data["data"]["metrics"]["used_ram_gb"]
                ram_percent = (used_ram_gb / total_ram_gb) * 100 if total_ram_gb > 0 else 0
                logger.info(f"Metrics for pod {pod_id} with service name {service_name}: CPU: {cpu_percent}%, RAM: {used_ram_gb}/{total_ram_gb} GB")

                etcd_key = f"{service_name}-{pod_id}"
                logger.info(f"etcd key: {etcd_key}")

                payload = {
                    etcd_key: {"cpu": cpu_percent, "ram": used_ram_gb, "disk": 0}
                }

                # try to send to node manager endpoint
                status_url = f"http://node-manager:80/services/metrics"
                logger.info(f"Sending metrics to node manager: {status_url}")
                logger.info(f"Payload: {payload}")
                try:
                    response = await asyncio.to_thread(
                        requests.post, status_url, json=payload
                    )
                    if response.status_code == 200:
                        logger.info(f"Metrics sent successfully: {response.json()}")
                    else:
                        logger.error(
                            f"Failed to send metrics: {response.status_code} - {response.text}"
                        )
                except requests.exceptions.ConnectionError as e:
                    logger.warning(
                        f"Could not connect to the node manager: {str(e)}"
                    )
                except Exception as e:
                    logger.error(f"Error sending metrics to node manager: {str(e)}")

            elif data["type"] == "status":
                logger.info(f"Status update for pod {pod_id}: {data['data']['status']} - {data['data'].get('message', '')}")
                pod_service.report_pod_status(pod_id, data["data"]["status"])
    except WebSocketDisconnect:
        logger.warning(f"Pod {pod_id} disconnected, initiating reconnection strategy")
        await handle_pod_disconnection(pod_id, pod_service)
