from app.schema.deploy import StatusChangeRequest
import requests
from app.utils.logger import logger

class StatusReporter:
    def __init__(self):
        self.status_url = "http://node-manager:80/services/change_status"

    def report_status(self, pod_id: str, old_status: str, new_status: str) -> None:
        logger.info(f"Reporting status change for pod {pod_id}: {old_status} -> {new_status}")
        full_url = f"{self.status_url}/{pod_id}"
        logger.debug(f"Status URL: {full_url}")

        # Map the status strings to the enum values
        status_mapping = {
            "created": "deployed",
            "running": "started",
            "error": "deployment_failed"
        }

        # Apply mapping if the status is in our mapping dict
        if new_status in status_mapping:
            new_status = status_mapping[new_status]
        if old_status in status_mapping:
            old_status = status_mapping[old_status]

        logger.debug(f"Mapped status: {new_status}")

        payload = {
            "service_instance_id": pod_id,
            "old_status": old_status,
            "new_status": new_status,
        }

        try:
            response = requests.post(full_url, params=payload)
            logger.debug(f"requested url: {response.url}" )
            if response.status_code != 200:
                logger.error(f"Error reporting status: {response.status_code} - {response.text}")
                return None
            return response.json()
        except requests.exceptions.ConnectionError as e:
            logger.warning(f"Could not connect to the node manager: {str(e)}")
            return None

def get_status_reporter():
    return StatusReporter()
