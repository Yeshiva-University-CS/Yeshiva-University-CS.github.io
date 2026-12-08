from abc import ABC, abstractmethod
import json
import httpx
from typing import TYPE_CHECKING, Dict, List, Optional, Any
import os
import sys
import time

# Add current and parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

if TYPE_CHECKING:
    from api_gateway import api_gateway

from models.resources import Resources
from models.service_instance import ServiceInstance, Status
from models.service import Service
from models.node_usage import NodeUsage
from models.cluster_metric import ClusterMetricV2
from models.node_metric import NodeMetricV2, NodeStatus
from models.service_metric import ServiceMetricV2
from models.node_usage import NodeUsage
from models.container_metrics import Cresources


class StorageService(ABC):
    """Abstract interface for key-value storage systems."""

    @abstractmethod
    def put(self, key: str, value: Any) -> None:
        """Store a value at the given key."""
        pass

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value by key. Returns None if key doesn't exist."""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete a key. Returns True if key existed and was deleted."""
        pass

    @abstractmethod
    def get_prefix(self, prefix: str) -> Dict[str, Any]:
        """Get all keys and values with the given prefix."""
        pass

    @abstractmethod
    def delete_prefix(self, prefix: str) -> int:
        """Delete all keys with the given prefix. Returns count of deleted keys."""
        pass

    @abstractmethod
    def get_service_instances_deployed_on_worker(self, worker_name: str) -> List[str]:
        """Get all deployed services for a given worker."""
        pass

    # @abstractmethod
    # def put_instance_keys_for_service(self, service_name: str, service_keys: List[str]) -> None:
    #     """Store all service keys for a given service."""
    #     pass

    # @abstractmethod
    # def get_instance_keys_for_service(self, service_name: str) -> List[str]:
    #     """Retrieve all service keys for a given service."""
    #     pass

    @abstractmethod
    def get_service_instances_for_service(self, service_name: str) -> Dict[str, ServiceInstance]:
        """Retrieve all service instances for a given service."""
        pass

    @abstractmethod
    def put_service_instances_for_service(self, service_instances: List[ServiceInstance]) -> None:
        """Store all service instances for a given service."""
        pass

    @abstractmethod
    def get_worker_ips(self) -> Dict[str, str]:
        """Get all worker IPs from the storage."""
        pass

    @abstractmethod
    def mark_node_dead(self, node_id: str) -> bool:
        """
        Atomically mark a node as dead by deleting all keys under:
          /nodeMetrics/<node_id>
          /serviceMetrics/<node_id>
        and then setting /nodes/<node_id>/status to "dead".
        Returns:
            bool: True if the transaction succeeds, False otherwise.
        """
        pass

    @abstractmethod
    def change_status(self, worker_name: str, service_key: str, new_status: Status, old_status: Status = None, service_instance=None) -> bool:
        """
        Change the status of a service instance.
        Args:
            worker_name: Name of the worker node
            service_key: Unique key of the service instance
            new_status: New status to set
            old_status: Expected current status (None for new services)
            service_instance: Required for DEPLOY_REQUESTED, otherwise ignored
        Returns:
            bool: True if successful, False otherwise
        Raises:
            ValueError: If status doesn't match expected old_status or if transition is invalid
        """
        pass
    @abstractmethod
    def register_worker(self, worker_name: str, specs: Resources, current_usage: Resources) -> None:
        """Register a new worker with the given specs and usage."""
        pass

    @abstractmethod
    def get_node_metrics(self, worker_name: str):
        pass

    @abstractmethod
    def get_dead_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that have status "disconnected".

        Returns:
            List[str]: A list of node IDs that are disconnected
        """
        pass

    @abstractmethod
    def get_overloaded_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that are overloaded.
        A node is considered overloaded if its CPU, RAM, or disk usage exceeds 75% of its capacity.

        Returns:
            List[str]: A list of node IDs that are overloaded
        """
        pass

    @abstractmethod
    def reschedule_service(self, old_service_instance: ServiceInstance, new_worker: str) -> List:
        """
        Create a transaction to reschedule a service from one worker to another.

        Args:
            old_service_instance: The service instance to reschedule
            new_worker: The name of the new worker node to reschedule to

        Returns:
            List: A list of transaction operations to execute
        """
        pass


    @abstractmethod
    def get_cluster_info(self) -> ClusterMetricV2:
        """Query etcd and create NodeMetricV2 objects with their ServiceMetricV2 objects"""
        pass

    @abstractmethod
    def get_node_information(self, node_id: str) -> Optional[NodeMetricV2]:
        """
        Retrieves information for a specific node from etcd

        Args:
            node_id (str): The ID of the node to retrieve information for

        Returns:
            NodeMetricV2: The node metric object with updated information
        """
        pass

    @abstractmethod
    def get_service_information(self, service_instance_id:str) -> Optional[ServiceMetricV2]:
        pass

    @abstractmethod
    def put_container_metric(self, service_id: str, metrics: Dict[str, float]) -> None:
        """
        Store metrics for a container/service instance.

        Args:
            service_id: The unique ID of the service (format: service_name-node_id-replica_number)
            metrics: Dictionary containing resource metrics (cpu, ram, disk)
        """
        pass

class EtcdStorage(StorageService):
    """Etcd implementation of the StorageService interface."""

    def __init__(self, host='localhost', port=2379, **kwargs):
        """
        Initialize Etcd client connection.

        Args:
            host: Etcd host or load balancer address
            port: Etcd port (default 2379)
            **kwargs: Additional arguments for etcd3.client (ca_cert, cert_key, etc.)
        """
        import etcd3
        self.client = etcd3.client(host=host, port=port, **kwargs)

    def put(self, key: str, value: Any) -> None:
        """Store a value at the given key, serializing non-string values as JSON."""
        if not isinstance(value, str):
            value = json.dumps(value)
        self.client.put(key, value)

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value by key, attempting to deserialize JSON values."""
        result = self.client.get(key)
        if result[0] is None:
            return None

        # Decode bytes to string
        value_str = result[0].decode('utf-8')

        # Try to parse as JSON, return as string if not valid JSON
        try:
            return json.loads(value_str)
        except json.JSONDecodeError:
            return value_str

    def delete(self, key: str) -> bool:
        """Delete a key. Returns True if key existed and was deleted."""
        result = self.client.delete(key)
        return result

    def get_prefix(self, prefix: str) -> Dict[str, Any]:
        """Get all keys and values with the given prefix."""
        result = {}
        for item in self.client.get_prefix(prefix):
            value, metadata = item
            key = metadata.key.decode('utf-8')

            # Try to decode value as JSON, fallback to string
            try:
                value_str = value.decode('utf-8')
                result[key] = json.loads(value_str)
            except (json.JSONDecodeError, UnicodeDecodeError):
                result[key] = value.decode('utf-8', errors='replace')

        return result

    def delete_prefix(self, prefix: str) -> int:
        """Delete all keys with the given prefix. Returns count of deleted keys."""
        result = self.client.delete_prefix(prefix)
        return result.deleted


    def mark_node_dead(self, node_id: str) -> bool:
        """
        Mark a node as DISCONNECTED and delete only its metrics data:
        1. Delete all keys under /nodes/<node_id>/node_metrics/
        2. Delete all keys under /nodeMetrics/<node_id>/
        3. Set /nodes/<node_id>/status to "DISCONNECTED"
        """
        try:
            # Get node metrics keys to delete
            node_metrics_keys = []
            for item in self.client.get_prefix(f"/nodes/{node_id}/node_metrics/"):
                node_metrics_keys.append(item[1].key.decode('utf-8'))

            # Get nodeMetrics keys to delete
            node_metrics_global_keys = []
            for item in self.client.get_prefix(f"/nodeMetrics/{node_id}/"):
                node_metrics_global_keys.append(item[1].key.decode('utf-8'))

            service_metrics = []
            for item in self.client.get_prefix(f"/nodes/{node_id}/service_metrics/"):
                service_metrics.append(item[1].key.decode('utf-8'))

            # Setup transaction operations
            transaction_ops = []

            # Add delete operations for metrics keys
            for key in node_metrics_keys:
                transaction_ops.append(self.client.transactions.delete(key))

            for key in node_metrics_global_keys:
                transaction_ops.append(self.client.transactions.delete(key))

            for key in service_metrics:
                transaction_ops.append(self.client.transactions.delete(key))

            # Set node status to DISCONNECTED
            transaction_ops.append(self.client.transactions.put(f"/nodes/{node_id}/status", "DISCONNECTED"))

            # Execute the transaction
            success, _ = self.client.transaction(
                compare=[],  # No conditions
                success=transaction_ops,
                failure=[]
            )

            if not success:
                print(f"Transaction to mark node {node_id} as DISCONNECTED failed")
                return False

            # Verify the status was set correctly
            status = self.client.get(f"/nodes/{node_id}/status")[0]
            if status and status.decode('utf-8') != "DISCONNECTED":
                print(f"Warning: Node status was set but doesn't match expected value: {status.decode('utf-8')}")
                # Try to fix it directly
                self.client.put(f"/nodes/{node_id}/status", "DISCONNECTED")

            # Verify all node metrics were deleted
            remaining_metrics = list(self.client.get_prefix(f"/nodes/{node_id}/node_metrics"))
            if remaining_metrics:
                print(f"Warning: Some node metrics keys remain after deletion: {len(remaining_metrics)} keys")
                # Try to delete them directly
                for item in remaining_metrics:
                    key = item[1].key.decode('utf-8')
                    self.client.delete(key)

            return True
        except Exception as e:
            print(f"Error marking node {node_id} as DISCONNECTED: {e}")
            return False

    def get_service_instances_deployed_on_worker(self, worker_name: str) -> List[str]:
        """Get all deployed services for a given worker."""
        prefix = f"/nodes/{worker_name}/deployed"
        return list(self.get_prefix(prefix).keys())

    def get_service_instances_on_worker(self, worker_name: str) -> List[str]:
        """Get all service instances for a given worker across all status types."""
        statuses = [
            "deploy_requested",
            "deployed",
            "start_requested",
            "started",
            "stop_requested",
            "stopped",
        ]

        service_keys = set()
        # First collect all unique service keys
        for status in statuses:
            prefix = f"/nodes/{worker_name}/{status}"
            prefix_data = self.get_prefix(prefix)

            for full_path in prefix_data.keys():
                service_key = full_path.split('/')[-1]
                service_keys.add(service_key)

        # Now get the full service objects for each key
        service_instances = []
        for service_key in service_keys:
            # Extract service name from the service key (first part before the hyphen)
            service_name = service_key.split('-')[0]

            # Get the full service object
            service_data = self.get(f"/services/{service_name}/{service_key}")
            if service_data:
                service_instances.append(service_data)

        return service_instances


    def get_service_instances_for_service(self, service_name: str) -> Dict[str, ServiceInstance]:
        """Retrieve all service instances for a given service."""
        prefix = f"/services/{service_name}/"
        service_instances = {}
        for key, value in self.get_prefix(prefix).items():
            service_instance = ServiceInstance.from_dict(value)
            service_instances[service_instance.unique_id] = service_instance
        return service_instances

    def put_service_instances_for_service(self, service_instances: List[ServiceInstance]) -> None:
        """Store all service instances for a given service."""
        service_name = service_instances[0].service_name
        for instance in service_instances:
            key = f"/services/{service_name}/{instance.unique_id}"
            print(f"Storing service instance: {key} -> {instance}")
            self.put(key, instance.to_json_dict())

    def get_worker_ips(self) -> Dict[str, str]:
        """Get all worker IPs from the storage."""
        prefix = "/workers/"
        worker_ips = {}
        for key, value in self.get_prefix(prefix).items():
            parts = key.split('/')
            if len(parts) >= 3:
                worker_name = parts[2]
                worker_ips[worker_name] = value
        return worker_ips

    def change_status(self, worker_name: str, service_key: str, new_status: Status, service_instance=None) -> bool:
        """
        Change the status of a service instance.
        Args:
            worker_name: Name of the worker node
            service_key: Unique key of the service instance
            new_status: New status to set
            old_status: Expected current status (None for new services)
            service_instance: Required for DEPLOY_REQUESTED, otherwise ignored
        Returns:
            bool: True if successful, False otherwise
        Raises:
            ValueError: If status doesn't match expected old_status or if transition is invalid
        """
        try:
            # Extract service name from the service key
            service_name = service_key.split('-')[0]

            # Create transaction
            transaction = []

            # Handle DEPLOY_REQUESTED case (new service)
            if new_status == Status.DEPLOY_REQUESTED:
                if service_instance is None:
                    raise ValueError("service_instance is required for DEPLOY_REQUESTED")

                # # Verify service doesn't already exist
                # existing = self.get(f"/services/{service_name}/{service_key}")
                # if existing:
                #     raise ValueError(f"Service {service_key} already exists")

                # Prepare service instance JSON
                service_instance_json = json.dumps(service_instance.to_json_dict())

                # Add to transaction
                transaction.append(self.client.transactions.put(
                    f"/services/{service_name}/{service_key}",
                    service_instance_json
                ))
                transaction.append(self.client.transactions.put(
                    f"/nodes/{worker_name}/{new_status.value}/{service_key}",
                    service_instance_json
                ))

            else:
                # For existing services, verify current status
                service_instance_data = self.get(f"/services/{service_name}/{service_key}")
                print(service_instance_data)
                if not service_instance_data:
                    raise ValueError(f"Service {service_key} not found")

                # Deserialize the service instance
                if isinstance(service_instance_data, str):
                    service_instance_dict = json.loads(service_instance_data)
                else:
                    service_instance_dict = service_instance_data

                service_instance = ServiceInstance.from_dict(service_instance_dict)
                print(service_instance)
                # Verify current status matches expected old_status
                current_status = service_instance.status
                print (current_status)
                # if current_status != old_status:
                #     raise ValueError(f"Current status {current_status} doesn't match expected {old_status}")

                # Validate status transitions
                if new_status == Status.START_REQUESTED and current_status not in [Status.DEPLOYED, Status.STOPPED]:
                    raise ValueError(f"Cannot transition from {current_status} to {new_status}. Service must be DEPLOYED or STOPPED first.")

                if new_status == Status.STOP_REQUESTED and current_status != Status.STARTED:
                    raise ValueError(f"Cannot transition from {current_status} to {new_status}. Service must be STARTED first.")

                # Remove from old status location
                old_status_key = f"/nodes/{worker_name}/{current_status.value}/{service_key}"
                transaction.append(self.client.transactions.delete(old_status_key))

                # Update the status in the service instance
                service_instance.status = new_status

                # Prepare value for new status location
                service_instance_json = json.dumps(service_instance.to_json_dict())

                # Store in new status location
                new_status_key = f"/nodes/{worker_name}/{new_status.value}/{service_key}"
                transaction.append(self.client.transactions.put(new_status_key, service_instance_json))

                # Update the service instance in the services directory
                transaction.append(self.client.transactions.put(
                    f"/services/{service_name}/{service_key}",
                    service_instance_json
                ))

                if new_status == Status.DEPLOYED:
                    # Add booked resources
                    booked_resources = service_instance.requested_resources
                    prefix = f"/nodes/{worker_name}/node_metrics/booked_resources"
                    resources_data = self.get(prefix)
                    if resources_data:
                        current_booked_resources = Resources.from_dict(resources_data)
                    else:
                        current_booked_resources = Resources(cpu=0, ram=0, disk=0)
                    new_booked_resources = Resources(
                        cpu=current_booked_resources.get_cpu + booked_resources.get_cpu,
                        ram=current_booked_resources.get_ram + booked_resources.get_ram,
                        disk=current_booked_resources.get_disk + booked_resources.get_disk
                    )
                    transaction.append(self.client.transactions.put(
                        prefix,
                        json.dumps(new_booked_resources.to_json_dict())
                    ))

            # Execute the transaction
            success, _ = self.client.transaction(
                compare=[],  # No preconditions
                success=transaction,
                failure=[]
            )
            return success
        except ValueError as e:
            print(f"Status change error for {service_key}: {e}")
            raise
        except Exception as e:
            print(f"Error changing status for {service_key} on {worker_name}: {e}")
            return False

    def register_worker(self, worker_name: str, specs: Resources, current_usage: Resources ) -> None:
        """Register a new worker with the given specs and usage."""
        #use a transaction to ensure consistency
        transaction = []
        print(self.client)
        # Convert Resources objects to JSON strings
        specs_json = json.dumps(specs.to_json_dict())
        usage_json = json.dumps(current_usage.to_json_dict())
        print(specs_json, usage_json)

        transaction.append(self.client.transactions.put(
            f"/nodes/{worker_name}/node_metrics/current_usage",
            usage_json
        ))
        transaction.append(self.client.transactions.put(
            f"/nodes/{worker_name}/node_metrics/specs",
            specs_json
        ))
        # Execute the transaction
        success, _ = self.client.transaction(
            compare=[],  # No preconditions
            success=transaction,
            failure=[]
        )
        print(success)
        return success

    def service_exists(self, service_name: str) -> bool:
        """Check if a service with the given name exists."""
        prefix = f"/services/{service_name}/"
        return bool(self.get_prefix(prefix))

    def get_node_metrics(self, worker_name: str):
        current_usage_data = self.get(f"/nodes/{worker_name}/node_metrics/current_usage")
        booked_usage_data = self.get(f"/nodes/{worker_name}/node_metrics/booked_usage")
        total_capacity_data = self.get(f"/nodes/{worker_name}/node_metrics/specs")
        return current_usage_data, booked_usage_data, total_capacity_data

    def get_dead_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that have status "disconnected".

        Returns:
            List[str]: A list of node IDs that are disconnected
        """
        disconnected_nodes = []

        # Get all nodes from the /nodes/ directory
        nodes_prefix = "/nodes/"
        nodes_data = self.get_prefix(nodes_prefix)

        # Check each node's status
        for key, value in nodes_data.items():
            # Extract node_id from the key
            parts = key.split('/')
            if len(parts) >= 3 and parts[-1] == "status":
                node_id = parts[2]  # The node ID is the third part of the path

                # Check if status is "disconnected" (case insensitive)
                if isinstance(value, str) and value.lower() == "disconnected":
                    print(f"Node {node_id} is disconnected")
                    disconnected_nodes.append(node_id)

        return disconnected_nodes

    def get_overloaded_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that are overloaded.
        A node is considered overloaded if its CPU, RAM, or disk usage exceeds 75% of its capacity.

        Returns:
            List[str]: A list of node IDs that are overloaded
        """
        overloaded_nodes = []

        # Get all nodes from the /nodes/ directory
        nodes_prefix = "/nodes/"
        nodes_data = self.get_prefix(nodes_prefix)

        # Extract unique node IDs from the keys
        node_ids = set()
        for key in nodes_data.keys():
            parts = key.split('/')
            if len(parts) >= 3:
                node_id = parts[2]
                node_ids.add(node_id)

        # Check each node's resource usage
        for node_id in node_ids:
            try:
                # Get current usage and total capacity
                current_usage_data = self.get(f"/nodes/{node_id}/node_metrics/current_usage")
                total_capacity_data = self.get(f"/nodes/{node_id}/node_metrics/specs")

                # Skip if we can't get the data
                if not current_usage_data or not total_capacity_data:
                    continue

                # Convert to Resources objects
                current_usage = (
                    Resources.from_dict(current_usage_data)
                    if isinstance(current_usage_data, dict)
                    else Resources.from_dict(json.loads(current_usage_data))
                )

                total_capacity = (
                    Resources.from_dict(total_capacity_data)
                    if isinstance(total_capacity_data, dict)
                    else Resources.from_dict(json.loads(total_capacity_data))
                )

                # Calculate usage percentages
                cpu_percent = (current_usage.get_cpu / total_capacity.get_cpu * 100) if total_capacity.get_cpu > 0 else 0
                ram_percent = (current_usage.get_ram / total_capacity.get_ram * 100) if total_capacity.get_ram > 0 else 0
                disk_percent = (current_usage.get_disk / total_capacity.get_disk * 100) if total_capacity.get_disk > 0 else 0

                # Check if any resource exceeds 75% usage
                if cpu_percent >= 75 or ram_percent >= 75 or disk_percent >= 75:
                    overloaded_nodes.append(node_id)

            except Exception as e:
                print(f"Error checking if node {node_id} is overloaded: {e}")
                continue

        return overloaded_nodes

    def get_service_information(self, service_instance_id: str) -> Optional[ServiceMetricV2]:
        return None

    def reschedule_service(self, old_service_instance: ServiceInstance, new_worker: str) -> List:
        old_service_key = old_service_instance.get_unique_id
        old_worker = old_service_key.split('-')[1]
        service_name = old_service_key.split('-')[0]
        status = old_service_instance.get_status
        requested_resources = old_service_instance.get_requested_resources

        # Get the highest instance number for the service on the NEW worker node
        highest_instance = self.get_highest_instance_number(new_worker, service_name)
        # Increment by 1 to ensure a unique instance number on the new node
        new_instance_number = highest_instance + 1

        # Create the new service key with the new worker name and instance number
        new_service_key = f"{service_name}-{new_worker}-{new_instance_number}"
        print(f"Rescheduling service from {old_service_key} to {new_service_key}")

        new_service_instance = ServiceInstance(
            unique_id=new_service_key,
            status=status,
            service_name=service_name,
            image_url=old_service_instance.get_image_url,
            number_of_replicas=old_service_instance.get_number_of_replicas,
            requested_resources=requested_resources
        )

        new_booked_resources = self.get(f"/nodes/{new_worker}/node_metrics/booked_resources")
        if new_booked_resources:
            new_booked_resources = Resources.from_dict(new_booked_resources)
        else:
            new_booked_resources = Resources(cpu=0, ram=0, disk=0)

        updated_new_booked_resources = Resources(
            cpu=new_booked_resources.get_cpu + requested_resources.get_cpu,
            ram=new_booked_resources.get_ram + requested_resources.get_ram,
            disk=new_booked_resources.get_disk + requested_resources.get_disk
        )

        transaction = []
        transaction.append(self.client.transactions.delete(
            f"/services/{service_name}/{old_service_key}"
        ))
        transaction.append(self.client.transactions.put(
            f"/services/{service_name}/{new_service_key}",
            json.dumps(new_service_instance.to_json_dict())
        ))
        transaction.append(self.client.transactions.delete(
            f"/nodes/{old_worker}/{status.value}/{old_service_key}"
        ))
        transaction.append(self.client.transactions.put(
            f"/nodes/{new_worker}/{status.value}/{new_service_key}",
            json.dumps(new_service_instance.to_json_dict())
        ))
        transaction.append(self.client.transactions.put(
            f"/nodes/{new_worker}/node_metrics/booked_resources",
            json.dumps(updated_new_booked_resources.to_json_dict())
        ))

        return transaction

    def get_highest_instance_number(self, worker: str, service_name: str) -> int:
        """Get the highest instance number for a given service on a specific worker node.

        Args:
            worker: The worker node to check
            service_name: The service name to check

        Returns:
            int: The highest instance number found for the service on the worker
        """
        prefix = f"/nodes/{worker}"
        instance_keys = self.get_prefix(prefix).keys()
        highest_instance = 0
        for full_key in instance_keys:
            key = full_key.split('/')[-1]
            print(f"Key: {key}")
            # Check if this key is for the service we're looking for
            key_parts = key.split('-')
            if len(key_parts) >= 3:
                key_service_name = key_parts[0]
                key_worker_name = key_parts[1]
                if key_service_name == service_name and key_worker_name == worker:
                    try:
                        instance_num = int(key_parts[-1])
                        if instance_num > highest_instance:
                            highest_instance = instance_num
                    except ValueError:
                        # Skip if the instance number isn't a valid integer
                        pass
        return highest_instance

    # Leader election stuff
    def lease(self, ttl: int):
        return self.client.lease(ttl)

    def put_if_not_exists(self, key, value, lease):
        status, _ = self.client.transaction(
            compare=[
                self.client.transactions.create(key) == 0  # only if key does not exist
            ],
            success=[
                self.client.transactions.put(key, value, lease)
            ],
            failure=[]
        )
        return status  # True if success, False if key existed


    def watch(self, key: str):
        return self.client.watch(key)


    def get_cluster_info(self):
        """
        Query etcd and create ClusterMetricV2 object with NodeMetricV2 objects and their ServiceMetricV2 objects
        Uses a single transaction to get all data at once
        """
        # Create a ClusterMetricV2 object
        cluster_metric = ClusterMetricV2()

        # Get all data from etcd with proper case sensitivity in paths
        nodes_data = list(self.client.get_prefix("/nodes/"))
        node_metrics_data = list(self.client.get_prefix("/nodeMetrics/"))
        services_data = list(self.client.get_prefix("/services/"))

        # Process service instances data
        service_instances_map = {}  # Map of unique_id -> ServiceInstance
        for value, metadata in services_data:
            key = metadata.key.decode('utf-8')
            key_parts = key.split('/')
            if len(key_parts) >= 4:  # /services/service_name/unique_id
                unique_id = key_parts[3]
                try:
                    service_data = json.loads(value.decode('utf-8'))
                    service_instance = ServiceInstance.from_dict(service_data)
                    service_instances_map[unique_id] = service_instance
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # Skip entries that can't be parsed as JSON
                    continue

        # Process node metrics data (heartbeat timestamps)
        node_metrics_map = {}
        for value, metadata in node_metrics_data:
            key = metadata.key.decode('utf-8')
            key_parts = key.split('/')

            # Skip if this isn't a properly formatted node metrics key
            if len(key_parts) < 3 or key_parts[1] != 'nodeMetrics':
                continue

            node_id = key_parts[2]

            if node_id not in node_metrics_map:
                node_metrics_map[node_id] = {}

            # Store based on the remainder of the key path
            remainder_key = '/'.join(key_parts[3:])

            # For last_heartbeat, decode as a string
            if remainder_key == 'last_heartbeat':
                try:
                    node_metrics_map[node_id][remainder_key] = value.decode('utf-8')
                except UnicodeDecodeError:
                    # If we can't decode as UTF-8, store the raw bytes
                    node_metrics_map[node_id][remainder_key] = value

        # Process nodes data - organize by node_id for easier access
        nodes_data_map = {}
        for value, metadata in nodes_data:
            key = metadata.key.decode('utf-8')
            key_parts = key.split('/')

            # Skip if this isn't a properly formatted node key
            if len(key_parts) < 3 or key_parts[1] != 'nodes':
                continue

            node_id = key_parts[2]

            if node_id not in nodes_data_map:
                nodes_data_map[node_id] = {}

            # Store based on the remainder of the key path
            remainder_key = '/'.join(key_parts[3:])

            # Handle status specially since it's a string value
            if remainder_key == 'status':
                try:
                    nodes_data_map[node_id][remainder_key] = value.decode('utf-8')
                except UnicodeDecodeError:
                    nodes_data_map[node_id][remainder_key] = str(value)
            else:
                try:
                    # Try to parse as JSON
                    nodes_data_map[node_id][remainder_key] = json.loads(value.decode('utf-8'))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # Handle non-JSON values if any
                    try:
                        nodes_data_map[node_id][remainder_key] = value.decode('utf-8')
                    except UnicodeDecodeError:
                        # If we can't decode as UTF-8, store the raw bytes
                        nodes_data_map[node_id][remainder_key] = value

        # Now process each node with all the data we already have
        for node_id, node_data in nodes_data_map.items():
            # Check if we have the required specs and usage data
            if 'node_metrics/specs' in node_data and 'node_metrics/current_usage' in node_data:
                specs_data = node_data['node_metrics/specs']
                usage_data = node_data['node_metrics/current_usage']

                total_specs = Resources.from_dict(specs_data)
                resource_usage = Resources.from_dict(usage_data)

                # Get status or default to DISCONNECTED
                node_status_str = node_data.get('status', 'DISCONNECTED')
                node_status = NodeStatus.HEALTHY if node_status_str == 'HEALTHY' else NodeStatus.DISCONNECTED

                # Get heartbeat timestamp from nodeMetrics
                heartbeat_timestamp = 0
                if node_id in node_metrics_map and 'last_heartbeat' in node_metrics_map[node_id]:
                    try:
                        heartbeat_timestamp = int(node_metrics_map[node_id]['last_heartbeat'])
                    except ValueError:
                        # Default to current time if can't parse
                        heartbeat_timestamp = int(time.time() * 1000)

                # Create a NodeMetricV2 object
                node_metric = NodeMetricV2(
                    node_id=node_id,
                    status=node_status,
                    total_specs=total_specs,
                    resource_usage=resource_usage,
                    heartbeat_timestamp=heartbeat_timestamp,
                    services={}  # Initialize with empty dictionary
                )

                # Process service metrics for this node
                service_metrics_prefix = f"service_metrics/"
                for key, value in node_data.items():
                    if key.startswith(service_metrics_prefix):
                        service_id = key.replace(service_metrics_prefix, '')

                        if service_id in service_instances_map:
                            service_instance = service_instances_map[service_id]
                            # Use Cresources instead of Resources for service metrics
                            resource_usage = Cresources.from_dict(value)

                            # Create a ServiceMetricV2 object
                            service_metric = ServiceMetricV2.from_service_instance(service_instance, resource_usage)

                            # Add the service to the node (now stored in a dictionary)
                            node_metric.add_service(service_metric)

                # Add the node to the cluster
                cluster_metric.add_node(node_metric)

        return cluster_metric

    def put_container_metric(self, service_id: str, metrics: Dict[str, float]) -> None:
        """
        Store metrics for a container/service instance in etcd.

        Args:
            service_id: The unique ID of the service (format: service_name-node_id-replica_number)
            metrics: Dictionary containing resource metrics (cpu, ram, disk)
        """
        try:
            # Parse the service_id to extract node_id
            parts = service_id.split('-')
            if len(parts) < 3:
                raise ValueError(f"Invalid service_id format: {service_id}")

            # The node_id is the second-to-last part
            node_id_index = len(parts) - 2
            node_id = parts[node_id_index]

            # Create the key in the format /nodes/<node_id>/service_metrics/<service_id>
            key = f"/nodes/{node_id}/service_metrics/{service_id}"
            #print(key)

            # Create a Resources object for storing
            resources = Cresources.from_dict(metrics)

            json_value = json.dumps(resources.to_json_dict())
            # Store in etcd
            self.client.put(key, json_value)

            print(f"Updated metrics for service {service_id} on node {node_id}")
        except Exception as e:
            print(f"Error updating metrics for service {service_id}: {e}")
            raise

    def get_node_information(self, node_id: str):
        """
        Retrieves information for a specific node from etcd

        Args:
            node_id (str): The ID of the node to retrieve information for

        Returns:
            NodeMetricV2: The node metric object with updated information
        """

        # Get node specs
        specs_key = f"/Nodes/{node_id}/node_metrics/Specs"
        specs_result = self.client.get(specs_key)

        if not specs_result[0]:
            return None

        specs_data = json.loads(specs_result[0].decode('utf-8'))
        total_specs = Resources.from_dict(specs_data)

        # Get node current usage
        usage_key = f"/Nodes/{node_id}/node_metrics/Current_usage"
        usage_result = self.client.get(usage_key)

        if not usage_result[0]:
            return None

        usage_data = json.loads(usage_result[0].decode('utf-8'))
        node_usage = NodeUsage.from_dict(usage_data)

        # Get current time for heartbeat timestamp
        current_time = int(time.time())

        # Create a NodeMetricV2 object with updated heartbeat status
        node_metric = NodeMetricV2(
            node_id=node_id,
            status=NodeStatus.HEALTHY if (int(time.time()) - node_usage.get_heartbeat) < 45 else NodeStatus.NOT_CONNECTED,
            total_specs=total_specs,
            resource_usage=node_usage,
            heartbeat_timestamp=current_time,
            services=[]
        )

        # Get service metrics for this node
        service_metrics_prefix = f"/Nodes/{node_id}/service_metrics/"
        service_metrics_result = self.client.get_prefix(service_metrics_prefix)

        # We need service instances data to properly create ServiceMetricV2 objects
        service_instances_map = {}
        services_prefix = "/services/"
        services_result = self.client.get_prefix(services_prefix)

        for value, metadata in services_result:
            key = metadata.key.decode('utf-8')
            key_parts = key.split('/')
            if len(key_parts) >= 4:  # /services/service_name/unique_id
                unique_id = key_parts[3]
                service_data = json.loads(value.decode('utf-8'))
                service_instance = ServiceInstance.from_dict(service_data)
                service_instances_map[unique_id] = service_instance

        # Process service metrics
        for value, metadata in service_metrics_result:
            key = metadata.key.decode('utf-8')
            service_id = key.replace(service_metrics_prefix, '')

            # Map service_id to service instance data
            if service_id in service_instances_map:
                service_instance = service_instances_map[service_id]
                resource_data = json.loads(value.decode('utf-8'))
                resource_usage = Resources.from_dict(resource_data)

                # Create a ServiceMetricV2 object
                service_metric = ServiceMetricV2.from_service_instance(service_instance, resource_usage)

                # Add the service to the node
                node_metric.add_service(service_metric)

        return node_metric


def get_service_information(self, service_id: str):
    """
    Retrieves detailed information for a specific service

    Args:
        service_id (str): The unique ID of the service to retrieve information for

    Returns:
        ServiceMetricV2: The service metric object with updated information
    """
    # Parse the service_id to extract components
    service_parts = service_id.split('-')
    if len(service_parts) < 3:
        return None

    # Extract the node name from the service ID
    # Assuming format like "service_name-node1-1"
    node_name = service_parts[-2]  # Get the second-to-last part (node name)

    # Construct the service name from the remaining parts
    # If format is like "api-service-node1-1", service_name would be "api-service"
    service_name_parts = service_parts[:-2]  # Remove node and replication number
    service_name = "-".join(service_name_parts)

    # Get the service instance data from /services/<service_name>/<service_id>
    service_key = f"/services/{service_name}/{service_id}"
    service_result = self.client.get(service_key)

    if not service_result[0]:
        return None

    service_data = json.loads(service_result[0].decode('utf-8'))
    service_instance = ServiceInstance.from_dict(service_data)

    # Get the resource usage data for this service from the node
    resource_key = f"/Nodes/{node_name}/service_metrics/{service_id}"
    resource_result = self.client.get(resource_key)

    if not resource_result[0]:
        # If we have the service instance but no metrics, create a default metrics object
        resource_usage = Resources(cpu=0, ram=0, disk=0)
    else:
        resource_data = json.loads(resource_result[0].decode('utf-8'))
        resource_usage = Resources.from_dict(resource_data)

    # Create and return the ServiceMetricV2 object
    service_metric = ServiceMetricV2.from_service_instance(service_instance, resource_usage)

    return service_metric

class TestStorage(StorageService):
    """Test implementation of the StorageService interface using a dictionary."""

    def __init__(self, **kwargs):
        self.data = {}

    def put(self, key: str, value: Any) -> None:
        """Store a value at the given key."""
        self.data[key] = value

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value by key. Returns None if key doesn't exist."""
        return self.data.get(key)

    def delete(self, key: str) -> bool:
        """Delete a key. Returns True if key existed and was deleted."""
        if key in self.data:
            del self.data[key]
            return True
        return False

    def get_prefix(self, prefix: str) -> Dict[str, Any]:
        """Get all keys and values with the given prefix."""
        return {k: v for k, v in self.data.items() if k.startswith(prefix)}

    def delete_prefix(self, prefix: str) -> int:
        """Delete all keys with the given prefix. Returns count of deleted keys."""
        keys = [k for k in self.data.keys() if k.startswith(prefix)]
        for key in keys:
            del self.data[key]
        return len(keys)

    def mark_node_dead(self, node_id: str) -> bool:
        """
        In-memory equivalent: delete all keys under:
          /nodeMetrics/<node_id> and /serviceMetrics/<node_id>
        and then set /nodes/<node_id>/status to "dead".
        """
        try:
            # Delete keys under /nodeMetrics/<node_id>
            keys_to_delete = [k for k in self.data if k.startswith(f"/nodeMetrics/{node_id}")]
            for k in keys_to_delete:
                del self.data[k]

            # Delete keys under /serviceMetrics/<node_id>
            keys_to_delete = [k for k in self.data if k.startswith(f"/serviceMetrics/{node_id}")]
            for k in keys_to_delete:
                del self.data[k]

            # Mark node as dead
            self.data[f"/nodes/{node_id}/status"] = "dead"
            return True
        except Exception as e:
            print(f"Error marking node {node_id} as dead in test storage: {e}")
            return False

    def get_service_instances_deployed_on_worker(self, worker_name: str) -> List[str]:
        """Get all deployed services for a given worker."""
        prefix = f"/nodes/{worker_name}/deployed"
        return list(self.get_prefix(prefix).keys())

    # def put_instance_keys_for_service(self, service_name: str, service_keys: List[str]) -> None:
    #     """Store all service keys for a given service."""
    #     key = f"/services/{service_name}"
    #     self.put(key, service_keys)

    # def get_instance_keys_for_service(self, service_name: str) -> List[str]:
    #     """Retrieve all service keys for a given service."""
    #     key = f"/services/{service_name}"
    #     return self.get(key) or []

    def get_service_instances_for_service(self, service_name: str) -> Dict[str, ServiceInstance]:
        """Retrieve all service instances for a given service."""
        prefix = f"/services/{service_name}/"
        return {k: v for k, v in self.get_prefix(prefix).items()}

    def put_service_instances_for_service(self, service_instances: List[ServiceInstance]) -> None:
        """Store all service instances for a given service."""
        service_name = service_instances[0].service_name
        for instance in service_instances:
            key = f"/services/{service_name}/{instance.unique_id}"
            print(f"Storing service instance: {key} -> {instance}")
            self.put(key, instance.to_json_dict())

    def get_worker_ips(self) -> Dict[str, str]:
        """Get all worker IPs from the storage."""
        prefix = "/workers/"
        return {k: v for k, v in self.get_prefix(prefix).items()}

    def change_status(self, worker_name: str, service_key: str, new_status: Status, old_status: Status = None, service_instance=None) -> bool:
        """
        Change the status of a service instance.
        Args:
            worker_name: Name of the worker node
            service_key: Unique key of the service instance
            new_status: New status to set
            old_status: Expected current status (None for new services)
            service_instance: Required for DEPLOY_REQUESTED, otherwise ignored
        Returns:
            bool: True if successful, False otherwise
        Raises:
            ValueError: If status doesn't match expected old_status or if transition is invalid
        """
        try:
            # Extract service name from the service key
            service_name = service_key.split('-')[0]

            # Handle DEPLOY_REQUESTED case (new service)
            if new_status == Status.DEPLOY_REQUESTED:
                if old_status is not None:
                    raise ValueError("old_status must be None for DEPLOY_REQUESTED")

                if service_instance is None:
                    raise ValueError("service_instance is required for DEPLOY_REQUESTED")

                # Verify service doesn't already exist
                existing = self.get(f"/services/{service_name}/{service_key}")
                if existing:
                    raise ValueError(f"Service {service_key} already exists")

                # Store service instance in services directory - store the JSON dict
                self.put(f"/services/{service_name}/{service_key}", service_instance.to_json_dict())

                # Store in worker status directory
                self.put(f"/nodes/{worker_name}/{new_status.value}/{service_key}", service_instance.to_json_dict())
            else:
                # For existing services, verify current status
                service_instance_data = self.get(f"/services/{service_name}/{service_key}")
                if not service_instance_data:
                    raise ValueError(f"Service {service_key} not found")

                # Verify current status matches expected old_status
                current_status = Status(service_instance_data['status'])
                if current_status != old_status:
                    raise ValueError(f"Current status {current_status} doesn't match expected {old_status}")

                # Validate status transitions
                if new_status == Status.START_REQUESTED and old_status not in [Status.DEPLOYED, Status.STOPPED]:
                    raise ValueError(f"Cannot transition from {old_status} to {new_status}. Service must be DEPLOYED or STOPPED first.")

                if new_status == Status.STOP_REQUESTED and old_status != Status.STARTED:
                    raise ValueError(f"Cannot transition from {old_status} to {new_status}. Service must be STARTED first.")

                # Remove from old status location
                old_status_key = f"/nodes/{worker_name}/{old_status.value}/{service_key}"
                if old_status_key in self.data:
                    del self.data[old_status_key]

                # Update the status in the service instance data
                service_instance_data['status'] = new_status.value

                # Store in new status location
                new_status_key = f"/nodes/{worker_name}/{new_status.value}/{service_key}"
                self.put(new_status_key, service_instance_data)

                # Update in the services directory
                self.put(f"/services/{service_name}/{service_key}", service_instance_data)

            return True
        except ValueError as e:
            print(f"Status change error for {service_key}: {e}")
            raise
        except Exception as e:
            print(f"Error changing status for {service_key} on {worker_name}: {e}")
            return False

    def register_worker(self, worker_name: str, specs: Resources, current_usage: Resources) -> None:
        """Register a new worker with the given specs and usage."""
        self.data[f"/nodes/{worker_name}/node_metrics/current_usage"] = current_usage.to_json_dict()
        self.data[f"/nodes/{worker_name}/node_metrics/specs"] = specs.to_json_dict()
        return True

    def get_node_metrics(self, worker_name: str):
        """Get node metrics."""
        current_usage_data = self.get(f"/nodes/{worker_name}/node_metrics/current_usage")
        booked_usage_data = self.get(f"/nodes/{worker_name}/node_metrics/booked_usage")
        total_capacity_data = self.get(f"/nodes/{worker_name}/node_metrics/specs")
        return current_usage_data, booked_usage_data, total_capacity_data

    def get_dead_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that have status "disconnected".

        Returns:
            List[str]: A list of node IDs that are disconnected
        """
        disconnected_nodes = []

        # Find all keys that match the pattern /nodes/{node_id}/status
        for key, value in self.data.items():
            parts = key.split('/')
            if len(parts) >= 4 and parts[1] == "nodes" and parts[3] == "status":
                node_id = parts[2]  # The node ID is the third part of the path

                # Check if status is "disconnected" (case insensitive)
                if isinstance(value, str) and value.lower() == "disconnected":
                    disconnected_nodes.append(node_id)

        return disconnected_nodes

    def get_overloaded_nodes(self) -> List[str]:
        """
        Check all nodes in the system and return a list of node IDs that are overloaded.
        A node is considered overloaded if its CPU, RAM, or disk usage exceeds 75% of its capacity.

        Returns:
            List[str]: A list of node IDs that are overloaded
        """
        overloaded_nodes = []

        # Extract unique node IDs from the keys
        node_ids = set()
        for key in self.data.keys():
            parts = key.split('/')
            if len(parts) >= 3 and parts[1] == "nodes":
                node_id = parts[2]
                node_ids.add(node_id)

        # Check each node's resource usage
        for node_id in node_ids:
            try:
                # Get current usage and total capacity
                current_usage_data = self.get(f"/nodes/{node_id}/node_metrics/current_usage")
                total_capacity_data = self.get(f"/nodes/{node_id}/node_metrics/specs")

                # Skip if we can't get the data
                if not current_usage_data or not total_capacity_data:
                    continue

                # Convert to Resources objects if needed
                if not isinstance(current_usage_data, Resources):
                    current_usage = Resources.from_dict(current_usage_data)
                else:
                    current_usage = current_usage_data

                if not isinstance(total_capacity_data, Resources):
                    total_capacity = Resources.from_dict(total_capacity_data)
                else:
                    total_capacity = total_capacity_data

                # Calculate usage percentages
                cpu_percent = (current_usage.get_cpu / total_capacity.get_cpu * 100) if total_capacity.get_cpu > 0 else 0
                ram_percent = (current_usage.get_ram / total_capacity.get_ram * 100) if total_capacity.get_ram > 0 else 0
                disk_percent = (current_usage.get_disk / total_capacity.get_disk * 100) if total_capacity.get_disk > 0 else 0

                # Check if any resource exceeds 75% usage
                if cpu_percent >= 75 or ram_percent >= 75 or disk_percent >= 75:
                    overloaded_nodes.append(node_id)

            except Exception as e:
                print(f"Error checking if node {node_id} is overloaded: {e}")
                continue

        return overloaded_nodes

    def get_cluster_info(self) -> ClusterMetricV2:
        """
        Query test storage and create ClusterMetricV2 object with NodeMetricV2 objects and their ServiceMetricV2 objects
        """
        # Create a ClusterMetricV2 object
        cluster_metric = ClusterMetricV2()

        # Extract unique node IDs from the keys
        node_ids = set()
        for key in self.data.keys():
            parts = key.split('/')
            if len(parts) >= 3 and parts[1] == "nodes":
                node_id = parts[2]
                node_ids.add(node_id)

        # Process each node
        for node_id in node_ids:
            try:
                # Get node information
                node_info = self.get_node_information(node_id)
                if node_info:
                    # Add the node to the cluster
                    cluster_metric.add_node(node_info)
            except Exception as e:
                print(f"Error processing node {node_id}: {e}")

        return cluster_metric

    #it's for etcd, should really be changed to something else
    def put_container_metric(self, service_id: str, metrics: Dict[str, float]) -> None:
        """
        Store metrics for a container/service instance in test storage.

        Args:
            service_id: The unique ID of the service (format: service_name-node_id-replica_number)
            metrics: Dictionary containing resource metrics (cpu, ram, disk)
        """
        try:
            # Parse the service_id to extract node_id
            parts = service_id.split('-')
            if len(parts) < 3:
                raise ValueError(f"Invalid service_id format: {service_id}")

            # The node_id is the second-to-last part
            node_id_index = len(parts) - 2
            node_id = parts[node_id_index]

            # Create the key in the format /nodes/<node_id>/service_metrics/<service_id>
            key = f"/nodes/{node_id}/service_metrics/{service_id}"

            # Create a Resources object for storing
            resources = Resources.from_dict(metrics)

            # Store in dictionary
            self.put(key, resources.to_json_dict())

            print(f"Updated metrics for service {service_id} on node {node_id}")
        except Exception as e:
            print(f"Error updating metrics for service {service_id}: {e}")
            raise

    def get_node_information(self, node_id: str) -> Optional[NodeMetricV2]:
        """
        Retrieves information for a specific node from test storage

        Args:
            node_id (str): The ID of the node to retrieve information for

        Returns:
            NodeMetricV2: The node metric object with updated information
        """
        try:
            # Get node specs
            specs_data = self.get(f"/nodes/{node_id}/node_metrics/specs")
            if not specs_data:
                return None

            # Convert to Resources object if needed
            if not isinstance(specs_data, Resources):
                total_specs = Resources.from_dict(specs_data)
            else:
                total_specs = specs_data

            # Get node current usage
            usage_data = self.get(f"/nodes/{node_id}/node_metrics/current_usage")
            if not usage_data:
                return None

            # Convert to Resources object if needed
            if not isinstance(usage_data, Resources):
                resource_usage = Resources.from_dict(usage_data)
            else:
                resource_usage = usage_data

            # Get node status
            status_data = self.get(f"/nodes/{node_id}/status")
            status = NodeStatus.HEALTHY
            if status_data and status_data.lower() == "disconnected":
                status = NodeStatus.NOT_CONNECTED

            # Get heartbeat timestamp
            heartbeat_timestamp = self.get(f"/nodeMetrics/{node_id}/last_heartbeat")
            if not heartbeat_timestamp:
                heartbeat_timestamp = int(time.time() * 1000)  # Use current time if not available
            else:
                heartbeat_timestamp = int(heartbeat_timestamp)

            # Create the NodeMetricV2 object
            node_metric = NodeMetricV2(
                node_id=node_id,
                status=status,
                total_specs=total_specs,
                resource_usage=resource_usage,
                heartbeat_timestamp=heartbeat_timestamp
            )

            # Get services for this node
            for status_type in ["deploy_requested", "deployed", "start_requested", "started", "stop_requested", "stopped"]:
                prefix = f"/nodes/{node_id}/{status_type}"
                services_data = self.get_prefix(prefix)

                for key, value in services_data.items():
                    service_id = key.split('/')[-1]
                    try:
                        # Create service instance
                        service_instance = ServiceInstance.from_dict(value)

                        # Get service metrics if available
                        service_metrics_key = f"/nodes/{node_id}/service_metrics/{service_id}"
                        metrics_data = self.get(service_metrics_key)

                        resource_usage = Resources(cpu=0, ram=0, disk=0)
                        if metrics_data:
                            if not isinstance(metrics_data, Resources):
                                resource_usage = Resources.from_dict(metrics_data)
                            else:
                                resource_usage = metrics_data

                        # Create ServiceMetricV2 object
                        service_metric = ServiceMetricV2.from_service_instance(
                            service_instance=service_instance,
                            resource_usage=resource_usage
                        )

                        # Add service to node
                        node_metric.add_service(service_metric)
                    except Exception as e:
                        print(f"Error processing service {service_id} for node {node_id}: {e}")

            return node_metric
        except Exception as e:
            print(f"Error getting node information for {node_id}: {e}")
            return None

    def get_service_information(self, service_instance_id: str) -> Optional[ServiceMetricV2]:
        """
        Retrieves detailed information for a specific service

        Args:
            service_instance_id (str): The unique ID of the service to retrieve information for

        Returns:
            ServiceMetricV2: The service metric object with updated information
        """
        try:
            # Parse the service_id to extract components
            service_parts = service_instance_id.split('-')
            if len(service_parts) < 3:
                return None

            # Extract the node name from the service ID
            # Assuming format like "service_name-node1-1"
            node_name = service_parts[1]  # Get the second part (node name)

            # Extract the service name (first part)
            service_name = service_parts[0]

            # Get the service instance data
            service_key = f"/services/{service_name}/{service_instance_id}"
            service_data = self.get(service_key)

            if not service_data:
                return None

            # Create service instance
            service_instance = ServiceInstance.from_dict(service_data)

            # Get the resource usage data for this service from the node
            resource_key = f"/nodes/{node_name}/service_metrics/{service_instance_id}"
            resource_data = self.get(resource_key)

            resource_usage = Resources(cpu=0, ram=0, disk=0)
            if resource_data:
                if not isinstance(resource_data, Resources):
                    resource_usage = Resources.from_dict(resource_data)
                else:
                    resource_usage = resource_data

            # Create and return the ServiceMetricV2 object
            service_metric = ServiceMetricV2.from_service_instance(
                service_instance=service_instance,
                resource_usage=resource_usage
            )

            return service_metric
        except Exception as e:
            print(f"Error getting service information for {service_instance_id}: {e}")
            return None

class StorageFactory:
    """Factory class to create storage service instances."""

    @staticmethod
    def create(storage_type: str, **config) -> StorageService:
        """
        Create and return a storage service instance.

        Args:
            storage_type: Type of storage ('etcd' or 'redis')
            **config: Configuration options for the storage service

        Returns:
            StorageService: An initialized storage service

        Raises:
            ValueError: If storage_type is not supported
        """
        if storage_type.lower() == 'etcd':
            return EtcdStorage(**config)
        elif storage_type.lower() == 'test':
            return TestStorage(**config)
        else:
            raise ValueError(f"Unsupported storage type: {storage_type}")


# Example usage
if __name__ == "__main__":
    # Configuration
    config = {
        'etcd': {
            'host': 'localhost',
            'port': 2379
        }
    }

    # Example with dependency injection
    def app_init(storage_service: StorageService):
        # # Store some data
        # storage_service.put('/app/config', {
        #     'version': '1.0.0',
        #     'debug': True,
        #     'features': ['auth', 'reporting', 'export']
        # })

        # # Retrieve data
        # config = storage_service.get('/app/config')
        # print(f"App config: {config}")

        while True:
            print("Enter a command:")
            print("1. Put")
            print("2. Get")
            print("3. Delete")
            print("4. Get Prefix")
            print("5. Delete Prefix")
            print("6. Get Service Instances For Service")
            print("7. Put Service Instances For Service")
            print("8. Get Worker IPs")
            print("9. Change Status")
            print("10. Register Worker")
            print("11. Exit")
            command = input("Command: ")
            if command == '1':
                key = input("Enter key: ")
                value = input("Enter value: ")
                storage_service.put(key, value)
            elif command == '2':
                key = input("Enter key: ")
                value = storage_service.get(key)
                print(f"Value: {value}")
            elif command == '3':
                key = input("Enter key: ")
                result = storage_service.delete(key)
                print(f"Deleted: {result}")
            elif command == '4':
                prefix = input("Enter prefix: ")
                values = storage_service.get_prefix(prefix)
                print(f"Values: {values}")
            elif command == '5':
                prefix = input("Enter prefix: ")
                count = storage_service.delete_prefix(prefix)
                print(f"Deleted {count} keys.")
            elif command == '6':
                service_name = input("Enter service name: ")
                instances = storage_service.get_service_instances_for_service(service_name)
                print(f"Service Instances: {instances}")
            elif command == '7':
                service_name = input("Enter service name: ")
                print("Enter JSON for service instances (one complete JSON object):")
                instances_json = input()

                try:
                    # Parse the JSON input
                    instances_data = json.loads(instances_json)

                    # Convert to list if it's a single object
                    if not isinstance(instances_data, list):
                        instances_data = [instances_data]

                    # Create ServiceInstance objects from the parsed data
                    instances = [ServiceInstance.from_dict(instance_data) for instance_data in instances_data]

                    # Call the storage service method
                    storage_service.put_service_instances_for_service(instances)
                    print(f"Successfully stored {len(instances)} service instance(s)")
                except json.JSONDecodeError as e:
                    print(f"Error parsing JSON: {e}")
                except Exception as e:
                    print(f"Error creating service instances: {e}")
            elif command == '8':
                worker_ips = storage_service.get_worker_ips()
                print(f"Worker IPs: {worker_ips}")
            elif command == '9':
                worker_name = input("Enter worker name: ")
                service_key = input("Enter service key: ")
                new_status = input("Enter new status: ")
                old_status = input("Enter old status (optional): ")
                if old_status:
                    old_status = Status[old_status]
                else:
                    old_status = None
                service_instance = None
                if new_status == 'DEPLOY_REQUESTED':
                    service_instance = ServiceInstance.from_dict(json.loads(input("Enter service instance JSON: ")))
                result = storage_service.change_status(worker_name, service_key, Status[new_status], old_status, service_instance)
                print(f"Status changed: {result}")
            elif command == '10':
                worker_name = input("Enter worker name: ")
                cpu = int(input("Enter CPU: "))
                ram = int(input("Enter RAM: "))
                disk = int(input("Enter Disk: "))
                data = {
                    "cpu": cpu,
                    "ram": ram,
                    "disk": disk
                }
                specs = Resources.from_dict(data)
                usage = {
                    "cpu": 0,
                    "ram": 0,
                    "disk": 0
                }
                current_usage = Resources.from_dict(usage)
                result = storage_service.register_worker(worker_name, specs, current_usage)
                print(f"Worker registered: {result}")
            elif command == '11':
                break
            else:
                print("Invalid command.")

    # # Initialize with etcd
    # etcd_storage = StorageFactory.create('etcd', **config['etcd'])
    # app_init(etcd_storage)

    # # Initialize with redis
    # redis_storage = StorageFactory.create('redis', **config['redis'])
    # app_init(redis_storage)

    # Initialize with test storage
    storage_type = input("Enter storage service (etcd/test): ")
    if storage_type == 'etcd':
        storage_service = StorageFactory.create('etcd', **config['etcd'])
    else:
        storage_service = StorageFactory.create('test')
    app_init(storage_service)
