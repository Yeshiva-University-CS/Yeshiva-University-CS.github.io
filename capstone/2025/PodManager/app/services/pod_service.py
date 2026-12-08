from app.models.pod import Pod
from typing import List
from app.schema.deploy import Status, StatusChangeRequest
from fastapi import Depends
from typing import Annotated
from app.repositories.pod_repository_interface import PodRepositoryInterface
from app.repositories.pod_repository import PodRepository, get_pod_repository
from app.services.status_reporter import StatusReporter, get_status_reporter
from app.utils.logger import logger

class PodService:

    def __init__(
        self,
        pod_repository: Annotated[PodRepositoryInterface, Depends(get_pod_repository)],
        status_reporter: Annotated[StatusReporter, Depends(get_status_reporter)],
    ):
        self.pod_repository = pod_repository
        self.status_reporter = status_reporter

    def check_pod_exists(self, pod_id: str) -> Pod | None:
        pod = self.pod_repository.get_pod(pod_id)
        if pod:
            logger.debug(f"Pod {pod_id} found in repository")
            return pod
        logger.debug(f"Pod {pod_id} not found in repository")
        return None

    def create_pod(self, pod: Pod) -> Pod:
        existing_pod = self.check_pod_exists(pod.id) 
        if existing_pod:
            logger.info(f"Pod {pod.id} already exists, returning existing pod")
            return existing_pod
        logger.info(f"Creating new pod with ID {pod.id} and name {pod.name}")
        return self.pod_repository.create_pod(pod)

    def update_pod(self, pod_id: str, **kwargs) -> None:
        logger.info(f"Updating pod {pod_id} with {kwargs}")
        self.pod_repository.update_pod(pod_id, **kwargs)

    def delete_pod(self, pod_id: str) -> None:
        logger.info(f"Deleting pod {pod_id}")
        self.pod_repository.delete_pod(pod_id)

    def get_pod(self, pod_id: str) -> Pod:
        logger.debug(f"Getting pod {pod_id}")
        return self.pod_repository.get_pod(pod_id)

    def get_all_pods(self) -> List[Pod]:
        logger.debug("Getting all pods")
        return self.pod_repository.get_all_pods()

    # Update a pod status then report it
    def report_pod_status(self, pod_id: str, status: str) -> None:
        pod = self.get_pod(pod_id)

        status_mapping = {
            "created": "deployed",
            "running": "started",
            "error": "deployment_failed",
        }

        if pod:

            old_status = pod.status
            new_status = status

            if new_status in status_mapping:
                new_status = status_mapping[new_status]
            if old_status in status_mapping:
                old_status = status_mapping[old_status]
            logger.info(f"Reporting status change for pod {pod_id}: {old_status} -> {new_status}")

            pod.status = new_status
            self.pod_repository.update_pod(pod_id, status=new_status)

            self.status_reporter.report_status(pod_id, old_status, new_status)
        else:
            logger.warning(f"Pod {pod_id} not found when reporting status change to {status}")
            self.status_reporter.report_status(pod_id, "deployment_failed", status)

def get_pod_service(pod_repository: Annotated[PodRepositoryInterface, Depends(PodRepository)],
    status_reporter: Annotated[StatusReporter, Depends(StatusReporter)],
):
    return PodService(pod_repository, status_reporter)
