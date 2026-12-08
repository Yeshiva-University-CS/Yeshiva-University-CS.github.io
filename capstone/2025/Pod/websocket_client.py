import json
import os
import random
import websockets
from container_manager import ContainerManager
from logger import Logger
import asyncio

class WebSocketClient:
    def __init__(self, pod_id, pod_manager_ip="pod-manager", ws_server_port="8000", container_manager=None):
        self.pod_id = pod_id
        self.uri = f"ws://{pod_manager_ip}:{ws_server_port}/ws/{pod_id}"
        self.container_manager = container_manager or ContainerManager()
        self.client_container_name = None
        self.image_url = None
        self.metrics_task = None
        self.logger = Logger()

        # Reconnection settings
        self.max_reconnect_attempts = 10
        self.base_delay = 1  # Start with 1 second delay
        self.max_delay = 60  # Maximum delay of 60 seconds
        self.reconnecting = False
        self.should_reconnect = True

    async def _start_metrics_collection(self, websocket):
        """Continuously collect and send container metrics at regular intervals"""
        try:
            # Wait for initial setup/container deployment before starting metrics collection
            await asyncio.sleep(5)

            while True:
                # Only collect metrics if we have a container running
                if self.client_container_name:
                    # Check if container is running before attempting to get metrics
                    is_running = await self.container_manager.check_container_running(self.client_container_name)

                    if is_running:
                        metrics, error = await self.container_manager.get_container_metrics(self.client_container_name)
                        if metrics:
                            # Send metrics via websocket
                            await self._send_metrics(websocket, metrics)
                        else:
                            self.logger.warning(f"Failed to get metrics: {error}")
                    else:
                        self.logger.debug(f"Container {self.client_container_name} is not running, skipping metrics collection")

                # Wait before next collection (adjust interval as needed)
                await asyncio.sleep(3)  # Collect metrics every 10 seconds
        except asyncio.CancelledError:
            # Task was cancelled, exit gracefully
            self.logger.debug("Metrics collection task cancelled")
            raise
        except Exception as e:
            self.logger.error(f"Error in metrics collection: {e}")

    async def _send_metrics(self, websocket, metrics):
        """Send container metrics via websocket"""
        try:
            message = {
                "type": "metrics",
                "data": {
                    "container": self.client_container_name,
                    "timestamp": asyncio.get_event_loop().time(),
                    "metrics": metrics
                }
            }
            self.logger.debug(f"Sending metrics: {message}")
            await websocket.send(json.dumps(message))
        except Exception as e:
            self.logger.error(f"Error sending metrics: {e}")

    async def run(self):
        self.should_reconnect = True
        reconnect_attempt = 0

        while self.should_reconnect:
            try:
                self.logger.info(f"Connecting to {self.uri}")
                async with websockets.connect(self.uri) as websocket:
                    self.logger.info("Connected to the websocket server.")
                    # Reset reconnection counter on successful connection
                    reconnect_attempt = 0
                    self.reconnecting = False

                    # Start metrics collection in the background
                    self.metrics_task = asyncio.create_task(
                        self._start_metrics_collection(websocket)
                    )
                    await self._handle_websocket_messages(websocket)

            except (
                websockets.exceptions.ConnectionClosedError,
                websockets.exceptions.ConnectionClosedOK,
            ) as e:
                # Expected closure
                self.logger.info(f"Connection closed: {e}")
                if not self.should_reconnect:
                    break
                await self._handle_reconnection(reconnect_attempt)
                reconnect_attempt += 1

            except Exception as e:
                self.logger.error(f"Websocket connection error: {e}")
                if not self.should_reconnect:
                    break
                await self._handle_reconnection(reconnect_attempt)
                reconnect_attempt += 1

            finally:
                # Clean up metrics task if it exists
                if self.metrics_task:
                    self.metrics_task.cancel()
                    try:
                        await self.metrics_task
                    except asyncio.CancelledError:
                        pass

    async def _handle_reconnection(self, attempt):
        if attempt >= self.max_reconnect_attempts:
            self.logger.warning(
                f"Maximum reconnection attempts ({self.max_reconnect_attempts}) reached. Giving up."
            )
            self.should_reconnect = False
            return

        # Exponential backoff with jitter
        delay = min(self.base_delay * (2**attempt), self.max_delay)
        # Add jitter to prevent thundering herd problem
        jitter = random.uniform(0, 0.5 * delay)
        total_delay = delay + jitter

        self.reconnecting = True
        self.logger.info(
            f"Attempting to reconnect in {total_delay:.2f} seconds (attempt {attempt + 1}/{self.max_reconnect_attempts})"
        )
        await asyncio.sleep(total_delay)

    def stop(self):
        """Stop reconnection attempts"""
        self.should_reconnect = False
        self.logger.info("Stopping WebSocket client reconnection attempts")

    async def _handle_websocket_messages(self, websocket):
        while True:
            response = await websocket.recv()
            data = json.loads(response)
            self.logger.debug(f"Received: {response}")

            message_type = data.get("type")
            handler = getattr(self, f"_handle_{message_type}", None)

            if handler:
                await handler(data, websocket)
            else:
                self.logger.warning(f"Unknown message type: {message_type}")
                await self._send_error(websocket, f"Unknown message type: {message_type}")

    async def _handle_connect(self, data, websocket):
        self.client_container_name = data["data"].get("client_container_name")
        self.image_url = data["data"].get("image_url")
        
        # Set environment variable for client container name
        if self.client_container_name:
            os.environ["CLIENT_CONTAINER_NAME"] = self.client_container_name
            self.logger.info(f"Connected to client container: {self.client_container_name}")
            # await self._send_status_message(websocket, "connected", "Connected to client container")
            # Try to start the container if it exists
            if await self.container_manager.check_container_exists(self.client_container_name):
                if await self.container_manager.check_container_running(self.client_container_name):
                    self.logger.info(f"Container {self.client_container_name} is already running")
                    # await self._send_status_message(websocket, "connected", "Container is already running")
                else:
                    self.logger.info(f"Container {self.client_container_name} exists but is stopped. Starting...")
                    success, error = await self.container_manager.start_container(self.client_container_name)
                    if success:
                        # await self._send_status_message(websocket, "connected", "Container started successfully")
                        self.logger.info(f"Container {self.client_container_name} started successfully")
                    else:
                        self.logger.error(f"Failed to start container: {error}")
                        # await self._send_error(websocket, error)
            else:
                self.logger.info(f"Container {self.client_container_name} does not exist. Creating...")
                container, error = await self.container_manager.create_container(
                    self.image_url, self.client_container_name
                )
                if container:
                    self.logger.info(f"Container {self.client_container_name} created successfully")
                    # await self._send_status_message(websocket, "connected", "Container created successfully")
                else:
                    self.logger.error(f"Failed to create container: {error}")
                    # await self._send_error(websocket, error)
        else:
            self.logger.warning("Connect message received but no client container name provided")
            # await self._send_error(websocket, "Client container name not provided")

    async def _handle_deploy(self, data, websocket):
        self.image_url = data["data"]["image_url"]
        self.client_container_name = data["data"]["client_container_name"]
        resources = data["data"]["resources"]
        os.environ["CLIENT_CONTAINER_NAME"] = self.client_container_name

        self.logger.info(f"Deploying image: {self.image_url} with resources: {resources}")

        # Check if container exists
        if await self.container_manager.check_container_exists(self.client_container_name):
            if await self.container_manager.check_container_running(self.client_container_name):
                self.logger.info(f"Container {self.client_container_name} already running")
                await self._send_status_message(websocket, "created", "The container is created")
            else:
                self.logger.info(f"Container {self.client_container_name} exists but is stopped. Restarting...")
                success, error = await self.container_manager.start_container(self.client_container_name)
                if success:
                    await self._send_status_message(websocket, "created", "The container is created")
                else:
                    self.logger.error(f"Failed to start container: {error}")
                    await self._send_error(websocket, error)
        else:
            # Create new container
            self.logger.info(f"Creating new container from image {self.image_url}")
            container, error = await self.container_manager.create_container(
                self.image_url, self.client_container_name
            )
            if container:
                self.logger.info(f"Container {self.client_container_name} created successfully")
                await self._send_status_message(websocket, "created", "The container is created")
            else:
                self.logger.error(f"Failed to create container: {error}")
                await self._send_error(websocket, error)

    async def _handle_stop(self, data, websocket):
        self.logger.info("Stopping the container")
        if self.client_container_name:
            success, error = await self.container_manager.stop_container(self.client_container_name)
            if success:
                self.logger.info(f"Container {self.client_container_name} stopped successfully")
                await self._send_status_message(websocket, "stopped", "The container is stopped")
            else:
                self.logger.error(f"Failed to stop container: {error}")
                await self._send_error(websocket, error)
        else:
            self.logger.warning("Stop command received but no container name provided")
            await self._send_error(websocket, "Container name not provided")

    async def _handle_run(self, data, websocket):
        self.logger.info("Starting the container")
        if self.client_container_name:
            if await self.container_manager.check_container_exists(self.client_container_name):
                success, error = await self.container_manager.start_container(self.client_container_name)
                if success:
                    self.logger.info(f"Container {self.client_container_name} started successfully")
                    await self._send_status_message(websocket, "running", "The container is running")
                else:
                    self.logger.error(f"Failed to start container: {error}")
                    await self._send_error(websocket, error)
            elif self.image_url:
                self.logger.info(f"Container does not exist, creating new one from image {self.image_url}")
                container, error = await self.container_manager.create_container(
                    self.image_url, self.client_container_name
                )
                if container:
                    self.logger.info(f"Container {self.client_container_name} created successfully")
                    await self._send_status_message(websocket, "running", "The container is running")
                else:
                    self.logger.error(f"Failed to create container: {error}")
                    await self._send_error(websocket, error)
            else:
                self.logger.warning("Run command received but no image URL provided")
                await self._send_error(websocket, "Image URL not provided")
        else:
            self.logger.warning("Run command received but no container name provided")
            await self._send_error(websocket, "Container name not provided")

    async def _handle_restart(self, data, websocket):
        self.logger.info("Restarting the container")
        if self.client_container_name:
            success, error = await self.container_manager.restart_container(self.client_container_name)
            if success:
                self.logger.info(f"Container {self.client_container_name} restarted successfully")
                await self._send_status_message(websocket, "running", "The container is running")
            else:
                self.logger.error(f"Failed to restart container: {error}")
                await self._send_error(websocket, error)
        else:
            self.logger.warning("Restart command received but no container name provided")
            await self._send_error(websocket, "Container name not provided")

    async def _handle_status(self, data, websocket):
        self.logger.info("Getting the status of the container")
        if self.client_container_name:
            status, error = await self.container_manager.get_container_status(self.client_container_name)
            if status:
                self.logger.info(f"Container {self.client_container_name} status: {status}")
                await self._send_status_message(websocket, status, None)
            else:
                self.logger.error(f"Failed to get container status: {error}")
                await self._send_error(websocket, error)
        else:
            self.logger.warning("Status command received but no container name provided")
            await self._send_error(websocket, "Container name not provided")

    async def _send_status_message(self, websocket, status, message=None):
        data = {"status": status}
        if message:
            data["message"] = message
        await websocket.send(json.dumps({"type": "status", "data": data}))
        self.logger.debug(f"Sent status message: {status}")

    async def _send_error(self, websocket, message):
        await websocket.send(json.dumps({
            "type": "status", 
            "data": {"status": "error", "message": message}
        }))
        self.logger.error(f"Sent error message: {message}")
