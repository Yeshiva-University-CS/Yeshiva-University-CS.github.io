import json
import os
import asyncio
import docker
from docker.errors import DockerException
from app.models.pod import Pod
from app.schema.deploy import Resources  
from app.services.pod_service import PodService, get_pod_service
from typing import Annotated
from fastapi import Depends
from app.services.pod_connection_manager import pod_connection_manager_instance
from app.utils.logger import logger

class PodFactory:

    def __init__(
        self,
        connection_manager,
        pod_service: Annotated[PodService, Depends(get_pod_service)],
    ):
        self.connection_manager = connection_manager
        self.docker_client = docker.from_env()
        self.pod_service = pod_service
        self.docker_client.login(username="shulman33", password="REDACTED")

    async def create_pod(self, unique_id: str, service_name: str, image_url: str, resources: Resources, number_of_replicas: int = 1):
        """Create a new pod as a Docker container on the host"""
        pod_id = unique_id

        deploy_number = unique_id.split("-")[-1]
        pod_name = f"{service_name}-{deploy_number}-{pod_id}-pod"
        client_container_name = f"{service_name}-{deploy_number}-{pod_id}-client"

        pod_manager = self.docker_client.containers.get("pod-manager")
        pod_manager_info = await asyncio.to_thread(
            self.docker_client.api.inspect_container, pod_manager.id
        )
        pod_manager_ip = pod_manager_info["NetworkSettings"]["IPAddress"]
        logger.info(f"Pod manager IP: {pod_manager_ip}")

        logger.info(f"Creating pod {pod_id} with name {pod_name}")

        ws_server_port = 8000  
        environment = {
            "POD_ID": pod_id,
            "POD_MANAGER_IP": "pod-manager",
            "WS_SERVER_PORT": str(ws_server_port),
            "DOCKER_HOST": os.environ["DOCKER_HOST"],
            "DOCKER_TLS_VERIFY": os.environ["DOCKER_TLS_VERIFY"],
            "DOCKER_CERT_PATH": os.environ["DOCKER_CERT_PATH"],
            "QUEUE_NAME": service_name,
            "CLIENT_CONTAINER_NAME": client_container_name,
        }

        volumes = {
            "/var/run/docker.sock": {"bind": "/var/run/docker.sock", "mode": "rw"}
        }

        try:
            default_network_name = pod_manager_info["NetworkSettings"][
                "Networks"
            ].popitem()[0]
            logger.info(f"Using network: {default_network_name}")
            environment["DOCKER_NETWORK"] = default_network_name

            pod = await asyncio.to_thread(
                self.docker_client.containers.run,
                image="shulman33/pod:unstable",
                name=pod_name,
                detach=True,
                network=default_network_name,
                # ports=port,
                environment=environment,
                volumes=volumes,
                # auto_remove=True,
                restart_policy={"Name": "always"},
                labels={
                    "managed-by": "pod-manager",
                    "unique-id": unique_id,
                    "pod-id": pod_id,
                },
            )

            logger.info(f"Pod {pod_id} created with name {pod_name}")
            # pod_info = await asyncio.to_thread(
            #     self.docker_client.api.inspect_container, pod.id
            # )
            pod_ip = pod_name
            pod_container_id = pod.id
            # Debug the values before creating the Pod
            logger.debug(f"Pod creation values: id={pod_id}, name={pod_name}, container_id={pod_container_id}, ip={pod_ip}, client_container_name={client_container_name}, client_image_url={image_url}, client_container_name={client_container_name}")
            self.pod_service.create_pod(
                Pod(
                    id=pod_id,
                    name=pod_name,
                    service_name=service_name,
                    number_of_replicas=number_of_replicas,
                    resources=resources.json(),
                    container_id=pod_container_id,
                    ip_address=pod_ip,
                    status="deploy_requested",
                    client_container_name=client_container_name,
                    client_image_url=image_url,
                )
            )

            message = {
                "type": "deploy",
                "data": {
                    "image_url": image_url,
                    "resources": resources.dict(),
                    "client_container_name": client_container_name,
                },
            }

            logger.info(f"Waiting for pod {pod_id} to connect...")
            await self.connection_manager.wait_for_connection(pod_id, timeout=10.0)

            logger.info(f"Sending message to pod {pod_id}: {message}")
            await self.connection_manager.send_to_pod(pod_id, json.dumps(message))

        except docker.errors.APIError as e:
            if e.status_code == 409:
                logger.warning(f"Pod {pod_id} already exists")
                # if container is stopped, restart it
                self.docker_client.containers.get(pod_name).start()
                logger.info(f"Pod {pod_id} already exists, starting it")
                self.pod_service.report_pod_status(pod_id=pod_id, status="deployed")
            else:
                logger.error(f"Docker error creating pod {pod_id}  for {unique_id}: {e}")
                self.pod_service.report_pod_status(
                    pod_id=pod_id, status="deployment_failed"
                )
        except DockerException as e:
            logger.error(f"Docker error creating pod {pod_id}  for {unique_id}: {e}")
            self.pod_service.report_pod_status(pod_id=pod_id, status="deployment_failed")
        except TimeoutError as e:
            logger.error(f"Timeout waiting for pod {pod_id} to connect: {e}")
            self.pod_service.report_pod_status(pod_id=pod_id, status="deployment_failed")
        except Exception as e:
            logger.error(f"Error creating pod {pod_id}: {e}")
            self.pod_service.report_pod_status(
                pod_id=pod_id, status="deployment_failed"
            )

def get_pod_factory(pod_service: Annotated[PodService, Depends(PodService)]):
    return PodFactory(pod_connection_manager_instance, pod_service)
