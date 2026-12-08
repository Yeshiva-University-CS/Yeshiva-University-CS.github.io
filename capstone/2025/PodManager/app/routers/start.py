from fastapi import APIRouter, BackgroundTasks
from app.schema.deploy import DeployRequest, DeployResponse, Status
from app.services.pod_connection_manager import pod_connection_manager_instance
import json
from datetime import datetime, timezone
from fastapi import Depends
from app.services.pod_service import get_pod_service, PodService
from typing import Annotated
from app.services.pod_factory import get_pod_factory, PodFactory
import docker 
from app.utils.logger import logger
router = APIRouter()

docker_client = docker.from_env()
docker_client.login(username="shulman33", password="REDACTED")

@router.post("/start")
async def start(deploy_request: DeployRequest, background_tasks: BackgroundTasks, pod_factory: Annotated[PodFactory, Depends(get_pod_factory)], pod_service: Annotated[PodService, Depends(get_pod_service)]) -> DeployResponse:
    existing_pod = pod_service.check_pod_exists(deploy_request.unique_id)
    if existing_pod is None:
        # If the pod does not exist, create it
        logger.info(f"Pod {deploy_request.unique_id} does not exist. Creating a new pod.")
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
            status=Status.START_REQUESTED,
            service_name=deploy_request.service_name,
            created_at=datetime.now(timezone.utc),
        )

    # If the pod container is not running, start it
    if existing_pod.status == "stopped":
        logger.info(f"Pod {deploy_request.unique_id} is stopped. Starting the pod.")
        try:
            container = docker_client.containers.get(existing_pod.container_id)
            container.start()
            existing_pod.status = "started"
            pod_service.update_pod(deploy_request.unique_id, status="started")
        except docker.errors.NotFound:
            logger.error(f"Container {existing_pod.container_id} not found. Creating a new pod.")
            background_tasks.add_task(
                pod_factory.create_pod,
                unique_id=deploy_request.unique_id,
                service_name=deploy_request.service_name,
                image_url=deploy_request.image_url,
                number_of_replicas=deploy_request.number_of_replicas,
                resources=deploy_request.requested_resources,
            )

    message = {
        "type": "run",
        "data": {},
    }
    background_tasks.add_task(pod_connection_manager_instance.send_to_pod, deploy_request.unique_id, json.dumps(message))

    return DeployResponse(
        unique_id=deploy_request.unique_id,
        status=Status.START_REQUESTED,
        service_name=deploy_request.service_name,
        created_at=datetime.now(timezone.utc),
    )
