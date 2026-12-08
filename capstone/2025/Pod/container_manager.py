import asyncio
import docker
from docker.errors import ImageNotFound, APIError
from logger import Logger

class ContainerManager:
    def __init__(self, network_name="bridge"):
        self.client = docker.from_env()
        self.client.login(username="shulman33", password="REDACTED")
        self.network_name = network_name
        self.image_url = None
        self.container_name = None
        self.logger = Logger()
        self.logger.info(f"ContainerManager initialized with network: {network_name}")

    async def check_container_exists(self, container_name):
        try:
            await asyncio.to_thread(self.client.containers.get, container_name)
            self.logger.debug(f"Container {container_name} exists")
            return True
        except docker.errors.NotFound:
            self.logger.debug(f"Container {container_name} does not exist")
            return False

    async def check_container_running(self, container_name):
        try:
            container = await asyncio.to_thread(self.client.containers.get, container_name)
            is_running = container.status == "running"
            self.logger.debug(f"Container {container_name} running status: {is_running}")
            return is_running
        except docker.errors.NotFound:
            self.logger.debug(f"Container {container_name} not found when checking running status")
            return False
        except APIError as e:
            self.logger.error(f"API error when checking container {container_name} status: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error when checking container {container_name} status: {e}")
            return False

    async def check_container_stopped(self, container_name):
        try:
            container = await asyncio.to_thread(self.client.containers.get, container_name)
            is_stopped = container.status == "exited"
            self.logger.debug(f"Container {container_name} stopped status: {is_stopped}")
            return is_stopped
        except docker.errors.NotFound:
            self.logger.debug(f"Container {container_name} not found when checking stopped status")
            return False
        except Exception as e:
            self.logger.error(f"Error checking container {container_name} stopped status: {e}")
            return False

    async def get_container(self, container_name):
        try:
            container = await asyncio.to_thread(self.client.containers.get, container_name)
            self.logger.debug(f"Retrieved container {container_name}")
            return container
        except docker.errors.NotFound:
            self.logger.debug(f"Container {container_name} not found")
            return None
        except Exception as e:
            self.logger.error(f"Error getting container {container_name}: {e}")
            return None

    async def create_container(self, image_url, container_name):
        self.logger.info(f"Creating container {container_name} from image {image_url}")
        try:
            container = await asyncio.to_thread(
                self.client.containers.run,
                image_url,
                name=container_name,
                detach=True,
                auto_remove=False,
                restart_policy={"Name": "always"},
                network=self.network_name,
            )
            self.image_url = image_url
            self.container_name = container_name
            self.logger.info(f"Container {container_name} created successfully")
            return container, None
        except ImageNotFound:
            error = f"Image not found: {image_url}"
            self.logger.error(error)
            return None, error
        except Exception as e:
            error = f"Error creating container: {e}"
            self.logger.error(error)
            return None, error

    async def start_container(self, container_name):
        self.logger.info(f"Starting container {container_name}")
        container = await self.get_container(container_name)
        if container:
            await asyncio.to_thread(container.start)
            self.logger.info(f"Container {container_name} started")
            return True, None
        self.logger.warning(f"Cannot start container {container_name}: not found")
        return False, "Container not found"

    async def stop_container(self, container_name):
        self.logger.info(f"Stopping container {container_name}")
        container = await self.get_container(container_name)
        if container:
            await asyncio.to_thread(container.stop)
            self.logger.info(f"Container {container_name} stopped")
            return True, None
        self.logger.warning(f"Cannot stop container {container_name}: not found")
        return False, "Container not found"

    async def restart_container(self, container_name):
        self.logger.info(f"Restarting container {container_name}")
        container = await self.get_container(container_name)
        if container:
            await asyncio.to_thread(container.restart)
            self.logger.info(f"Container {container_name} restarted")
            return True, None
        self.logger.warning(f"Cannot restart container {container_name}: not found")
        return False, "Container not found"

    async def get_container_status(self, container_name):
        self.logger.info(f"Getting status of container {container_name}")
        container = await self.get_container(container_name)
        if container:
            self.logger.debug(f"Container {container_name} status: {container.status}")
            return container.status, None
        self.logger.warning(f"Cannot get status of container {container_name}: not found")
        return None, "Container not found"

    async def get_container_metrics(self, container_name):
        try:
            container = await self.get_container(container_name)
            if container is None:
                self.logger.warning(f"Cannot get metrics for container {container_name}: not found")
                return None, "Container not found"

            self.logger.debug(f"Getting metrics for container {container_name}")
            stats = await asyncio.to_thread(container.stats, stream=False)

            # Calculate CPU usage percentage
            cpu_delta = stats["cpu_stats"]["cpu_usage"]["total_usage"] - stats["precpu_stats"]["cpu_usage"]["total_usage"]
            system_delta = stats["cpu_stats"]["system_cpu_usage"] - stats["precpu_stats"]["system_cpu_usage"]
            num_cpus = stats["cpu_stats"]["online_cpus"]

            # Calculate CPU percentage (avoid division by zero)
            cpu_percent = 0.0
            if system_delta > 0:
                cpu_percent = (cpu_delta / system_delta) * num_cpus * 100.0

            # Convert memory values from bytes to GB (1 GB = 1,073,741,824 bytes)
            gb_conversion = 1_073_741_824
            total_ram_gb = stats["memory_stats"]["limit"] / gb_conversion
            used_ram_gb = stats["memory_stats"]["usage"] / gb_conversion

            service_name = stats["name"].split("-")[0]
            if service_name.startswith("/"):
                service_name = service_name[1:]

            # Create simplified metrics object with calculated values
            metrics = {
                "service_name": service_name,
                "cpu_percent": round(cpu_percent, 2),  # Rounded to 2 decimal places
                "total_ram_gb": round(total_ram_gb, 2),
                "used_ram_gb": round(used_ram_gb, 2)
            }
            self.logger.info(f"Retrieved metrics for container {container_name}")
            self.logger.info(f"Metrics: {metrics}")
            return metrics, None
        except Exception as e:
            error = f"Error getting container metrics: {e}"
            self.logger.error(error)
            return None, error
