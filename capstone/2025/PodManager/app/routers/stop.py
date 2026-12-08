from fastapi import APIRouter, BackgroundTasks
from app.schema.deploy import DeployRequest, DeployResponse, Status
from app.services.pod_connection_manager import pod_connection_manager_instance
import json
from datetime import datetime, timezone
from app.utils.logger import logger
router = APIRouter()


@router.post("/stop")
# TODO: Change model to StopRequest
async def stop(deploy_request: DeployRequest, background_tasks: BackgroundTasks):
    message = {
        "type": "stop",
        "data": {},
    }
    logger.info(f"Sending stop request to pod {deploy_request.unique_id}")
    background_tasks.add_task(pod_connection_manager_instance.send_to_pod, deploy_request.unique_id, json.dumps(message))

    # TODO: Change model to StopResponse
    return DeployResponse(
        unique_id=deploy_request.unique_id,
        status=Status.STOP_REQUESTED,
        service_name=deploy_request.service_name,
        created_at=datetime.now(timezone.utc),
    )
