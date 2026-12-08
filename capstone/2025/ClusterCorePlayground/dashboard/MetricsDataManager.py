import threading
import time
import os
import logging
from typing import Dict, Optional, Set
from functools import wraps
import time
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.cluster_metric import ClusterMetricV2
#from trans_wrapper import TransWrapper  # Updated import to use TransWrapper
from storage_interface.storage_service_wrapper import EtcdStorage, StorageFactory
from aiopika_rabbitmq_consumer import AioPikaConsumer

# Set up logging
def setup_logger():
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)

    # Configure the logger
    logger = logging.getLogger('MetricsDataManager')
    logger.setLevel(logging.INFO)

    # Create file handler for logs/dataManager.log
    file_handler = logging.FileHandler('logs/dataManager.log')
    file_handler.setLevel(logging.INFO)

    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Create formatter and add it to the handlers
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add the handlers to the logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

class MetricsDataManager:
    """
    Thread-safe singleton data manager for cluster metrics.
    Provides centralized access to cluster metrics data with automatic refresh.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, host='localhost', port=2379):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(MetricsDataManager, cls).__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(self, host='localhost', port=2379):
        if self._initialized:
            return

        # Initialize with thread safety
        with self._lock:
            if not self._initialized:
                # Set up logger
                self.logger = setup_logger()
                self.logger.info("Initializing MetricsDataManager")

                # Store the host and port for later use
                self.etcd_host = host
                self.etcd_port = port

                # Create the TransWrapper instance for etcd access
                #self._trans_wrapper = TransWrapper(host=host, port=port)
                self.storage = EtcdStorage(host, port)
                self.logger.info(f"Created EtcdStorage with host={host}, port={port}")

                self._cluster_metrics = None
                self._last_refresh_time = 0
                self._refresh_interval = 4  # Refresh interval in seconds
                self._refresh_thread = None
                self._running = False
                self._access_lock = threading.RLock()  # Reentrant lock for data access
                self._initialized = True

                # Initialize RabbitMQ connector as a singleton
                # This will be created only once regardless of how many sessions are running
                self.rabbitmq_host = os.environ.get('RABBITMQ_HOST', 'localhost')
                self.queue_name = os.environ.get('QUEUE_NAME', 'message_queue')
                self.logger.info(f"RabbitMQ configuration: host={self.rabbitmq_host}, queue={self.queue_name}")

                # Get the singleton instance - this will either create or return the existing instance
                try:
                    self.conn = AioPikaConsumer(host=self.rabbitmq_host, queue_name=self.queue_name)
                    self.logger.info("Successfully created AioPikaConsumer instance")
                except Exception as e:
                    self.logger.error(f"Failed to create AioPikaConsumer: {e}")

    def thread_safe(method):
        """Decorator to make methods thread-safe using the instance lock"""
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            with self._access_lock:
                return method(self, *args, **kwargs)
        return wrapper

    @thread_safe
    def get_cluster_metrics(self) -> ClusterMetricV2:
        """Get the current cluster metrics, refreshing if necessary"""
        current_time = time.time()
        time_since_refresh = current_time - self._last_refresh_time

        # Refresh if data is stale or doesn't exist
        if self._cluster_metrics is None or time_since_refresh >= self._refresh_interval:
            self.logger.debug("Refreshing cluster metrics data (stale or nonexistent)")
            self._refresh_data()

        return self._cluster_metrics

    @thread_safe
    def _refresh_data(self):
        """Refresh the cluster metrics data"""
        try:
            self.logger.info(f"Connecting to etcd at {self.etcd_host}:{self.etcd_port}")

            # Get cluster info from etcd
            #self._cluster_metrics = self._trans_wrapper.getClusterInfo()
            self._cluster_metrics = self.storage.get_cluster_info()
            #self.logger.info(f"Retrieved cluster data with {len(self._cluster_metrics.nodes)} nodes")

            # Get service IDs from etcd and RabbitMQ
            etcd_service_ids = set(self._cluster_metrics.get_all_service_ids())
            pika_service_ids = set(self.conn.get_all_service_ids())

            self.logger.debug(f"Etcd service IDs: {etcd_service_ids}")
            self.logger.debug(f"RabbitMQ service IDs: {pika_service_ids}")

            # Find services to bind (in etcd but not in RabbitMQ)
            to_bind = etcd_service_ids - pika_service_ids
            if to_bind:
                self.logger.info(f"New services to bind: {to_bind}")
                self.conn.bind_to_headers(to_bind)

            # Get stopped services and unbind them
            to_unbind = self._cluster_metrics.get_all_stopped_service_ids()
            if to_unbind:
                self.logger.info(f"Service instances to unbind: {to_unbind}")
                for id in to_unbind:
                    self.conn.unbind_header(id)
                    self.logger.debug(f"Unbound service ID: {id}")

            self._last_refresh_time = time.time()
            #self.logger.info("Cluster data refresh completed successfully")

        except Exception as e:
            self.logger.error(f"Error refreshing cluster data: {e}", exc_info=True)
            # If refresh fails, keep the old data
            if self._cluster_metrics is None:
                # If no data exists yet, create empty cluster metrics
                self._cluster_metrics = ClusterMetricV2()
                self.logger.warning("Created empty ClusterMetricV2 due to refresh failure")

    @thread_safe
    def force_refresh(self):
        """Force an immediate data refresh"""
        self.logger.info("Forcing immediate data refresh")
        self._refresh_data()
        return self._cluster_metrics

    @thread_safe
    def set_refresh_interval(self, seconds: int):
        """Set the automatic refresh interval"""
        if self._refresh_interval == seconds:
            return

        if seconds < 1:
            seconds = 1  # Minimum 1 second to prevent excessive refreshing
            self.logger.warning(f"Refresh interval too small, setting to minimum value: {seconds}s")
        else:
            self.logger.info(f"Setting refresh interval to {seconds} seconds")

        self._refresh_interval = seconds

    def start_auto_refresh(self):
        """Start the background thread that automatically refreshes data"""
        with self._lock:
            if not self._running:
                self._running = True
                self.logger.info("Starting auto-refresh background thread")
                self._refresh_thread = threading.Thread(
                    target=self._auto_refresh_worker,
                    daemon=True,
                    name="MetricsAutoRefreshThread"
                )
                self._refresh_thread.start()
                self.logger.info(f"Auto-refresh thread started: {self._refresh_thread.name}")
            else:
                self.logger.info("Auto-refresh already running, ignoring start request")

    def stop_auto_refresh(self):
        """Stop the background refresh thread"""
        with self._lock:
            if self._running:
                self.logger.info("Stopping auto-refresh background thread")
                self._running = False
                if self._refresh_thread and self._refresh_thread.is_alive():
                    self.logger.debug(f"Waiting for thread {self._refresh_thread.name} to terminate")
                    self._refresh_thread.join(timeout=1.0)
                    if self._refresh_thread.is_alive():
                        self.logger.warning("Thread did not terminate within timeout period")
                    else:
                        self.logger.info("Thread terminated successfully")
            else:
                self.logger.info("Auto-refresh not running, ignoring stop request")

    def _auto_refresh_worker(self):
        """Worker function for the auto-refresh thread"""
        self.logger.info("Auto-refresh worker thread started")

        while self._running:
            try:
                # Get current refresh interval (which could be changed during runtime)
                with self._access_lock:
                    interval = self._refresh_interval

                self.logger.debug(f"Auto-refresh worker sleeping for {interval} seconds")
                # Sleep for the interval duration
                time.sleep(interval)

                # Refresh the data
                self.logger.debug("Auto-refresh worker refreshing data")
                self._refresh_data()

            except Exception as e:
                self.logger.error(f"Error in auto-refresh worker: {e}", exc_info=True)
                # Sleep briefly to prevent CPU spinning if there's a persistent error
                time.sleep(1)

        self.logger.info("Auto-refresh worker thread exiting")

    @thread_safe
    def get_last_refresh_time(self):
        """Get the timestamp of the last successful data refresh"""
        return self._last_refresh_time

    @thread_safe
    def get_real_time_log(self, service_id:str):
        """Get real-time logs for a specific service"""
        try:
            self.logger.info(f"Getting real-time logs for service: {service_id}")
            return self.conn.get_messages(service_id)
        except Exception as e:
            self.logger.error(f"Error getting messages for real-time logs: {e}", exc_info=True)
            return None

    @thread_safe
    def get_node_information(self, node_id: str):
        """Get information for a specific node"""
        try:
            self.logger.debug(f"Getting information for node: {node_id}")
            return self._cluster_metrics.get_node(node_id)
        except Exception as e:
            self.logger.error(f"Error getting node information for {node_id}: {e}", exc_info=True)
            return None

    @thread_safe
    def get_service_information(self, node_id: str, service_id: str):
        """Get information for a specific service"""
        try:
            self.logger.debug(f"Getting information for service: {service_id} on node: {node_id}")
            return self._cluster_metrics.get_node(node_id).get_service(service_id)
        except Exception as e:
            self.logger.error(f"Error getting service information for {service_id} on node {node_id}: {e}", exc_info=True)
            return None

# Convenience function to get the singleton instance
def get_metrics_manager(host='localhost', port=2379) -> MetricsDataManager:
    """Get the singleton metrics data manager instance"""
    return MetricsDataManager(host=host, port=port)

def display_cluster_info(cluster_info, manager=None, iteration=None):
    """Display cluster information in the specified format"""
    logger = logging.getLogger('MetricsDataManager')

    if iteration is not None:
        print(f"\n{'='*30} ITERATION {iteration} {'='*30}")
        logger.info(f"Displaying cluster info iteration {iteration}")
        if manager:
            print(f"Last refresh time: {time.ctime(manager.get_last_refresh_time())}")

    # Display node information
    for node_id, node in cluster_info.nodes.items():
        # Print service metrics for this node
        print(f"\n{node_id} Service Metrics:")
        for service_id, service in node.services.items():  # Updated to iterate through dictionary
            print(f"  Service ID: {service_id}")
            print(f"    CPU: {service.resource_usage.get_cpu}")
            print(f"    RAM: {service.resource_usage.get_ram}")
            print(f"    Disk: {service.resource_usage.get_disk}")

        # Print current node usage
        print(f"\n{node_id} Current Usage:")
        print(f"  CPU: {node.resource_usage.get_cpu}")
        print(f"  RAM: {node.resource_usage.get_ram}")
        print(f"  Disk: {node.resource_usage.get_disk}")
        print(f"  Heartbeat: {node.heartbeat_timestamp}")

        # Print node specs
        print(f"\n{node_id} Specs:")
        print(f"  CPU: {node.total_specs.get_cpu}")
        print(f"  RAM: {node.total_specs.get_ram}")
        print(f"  Disk: {node.total_specs.get_disk}")

        # Print resource utilization percentages
        print(f"\n{node_id} Resource Utilization:")
        print(f"  CPU: {node.cpu_usage_percent():.2f}%")
        print(f"  RAM: {node.ram_usage_percent():.2f}%")
        print(f"  Disk: {node.disk_usage_percent():.2f}%")

    # Group service instances by service name
    service_instances = {}
    for node_id, node in cluster_info.nodes.items():
        for service_id, service in node.services.items():  # Updated to iterate through dictionary
            service_name = service_id.split('-')[0]  # Extract service name from ID

            if service_name not in service_instances:
                service_instances[service_name] = []

            service_instances[service_name].append(service)

    # Print service instances
    print("\nService Instances:")
    for service_name, instances in service_instances.items():
        print(f"\n{service_name}:")
        for instance in instances:
            print(f"  Instance ID: {instance.unique_id}")
            print(f"    Status: {instance.status.value}")
            print(f"    Image URL: {instance.image_url}")
            print(f"    Replicas: {instance.number_of_replicas}")
            print(f"    Resources:")
            print(f"      CPU: {instance.get_requested_resources.get_cpu}")
            print(f"      RAM: {instance.get_requested_resources.get_ram}")
            print(f"      Disk: {instance.get_requested_resources.get_disk}")

    # Print cluster-wide resource utilization
    print("\nCluster Resource Utilization:")
    print(f"  CPU: {cluster_info.total_cpu_usage()}/{cluster_info.total_cpu_capacity()} ({cluster_info.cpu_usage_percent():.2f}%)")
    print(f"  RAM: {cluster_info.total_ram_usage()}/{cluster_info.total_ram_capacity()} ({cluster_info.ram_usage_percent():.2f}%)")
    print(f"  Disk: {cluster_info.total_disk_usage()}/{cluster_info.total_disk_capacity()} ({cluster_info.disk_usage_percent():.2f}%)")

    # Log stopped services
    stopped_services = cluster_info.get_all_stopped_service_ids()
    if stopped_services:
        logger.info(f"Stopped services detected: {stopped_services}")

# def main():
#     """Main function to test the MetricsDataManager singleton"""
#     logger = logging.getLogger('MetricsDataManager')
#     logger.info("Starting MetricsDataManager test")

#     print("Testing MetricsDataManager Singleton Pattern")
#     print("=" * 50)

#     # Create two instances of the MetricsDataManager
#     print("Creating two instances of MetricsDataManager...")
#     manager1 = MetricsDataManager(host='localhost', port=2379)
#     manager2 = get_metrics_manager(host='localhost', port=2379)

#     # Test that they are the same instance
#     print(f"manager1 id: {id(manager1)}")
#     print(f"manager2 id: {id(manager2)}")
#     print(f"Are they the same object? {id(manager1) == id(manager2)}")

#     if id(manager1) != id(manager2):
#         logger.error("Singleton pattern is not working!")
#         print("ERROR: Singleton pattern is not working!")
#         sys.exit(1)

#     logger.info("Singleton pattern verified successfully")
#     print("\nSingleton pattern verified successfully!")
#     print("=" * 50)

#     # Set up the manager for background updates
#     print("Setting up background refresh...")
#     manager1.set_refresh_interval(5)  # Refresh every 5 seconds
#     manager1.start_auto_refresh()

#     try:
#         # Force an initial refresh to make sure we have data
#         print("Forcing initial refresh...")
#         cluster_info = manager1.force_refresh()

#         # Check if we got valid data
#         if cluster_info is None or not hasattr(cluster_info, 'nodes'):
#             logger.error("Failed to get valid cluster metrics")
#             print("ERROR: Failed to get valid cluster metrics!")
#             sys.exit(1)

#         logger.info("Initial cluster data retrieved successfully")
#         print("Initial cluster data retrieved successfully!")
#         print("=" * 50)

#         # Poll and display cluster info 5 times with 3 second intervals
#         print("\nPolling cluster information 5 times with 3 second intervals...")
#         for i in range(5):
#             logger.info(f"Starting poll iteration {i+1}")
#             # Get the cluster metrics (should refresh automatically if stale)
#             cluster_info = manager1.get_cluster_metrics()

#             # Display the cluster information with iteration number
#             display_cluster_info(cluster_info, manager=manager1, iteration=i+1)

#             # Sleep for 3 seconds before next poll
#             if i < 4:  # Don't sleep after the last iteration
#                 print(f"\nSleeping for 3.5 seconds...\n")
#                 time.sleep(5)

#         print("\n" + "=" * 50)
#         logger.info("Testing complete")
#         print("Testing complete!")

#     except KeyboardInterrupt:
#         logger.warning("Test interrupted by user")
#         print("\nTest interrupted by user.")
#     except Exception as e:
#         logger.error(f"Error during testing: {e}", exc_info=True)
#         print(f"Error during testing: {e}")
#         #import traceback
#         #traceback.print_exc()
#     finally:
#         # Clean up by stopping the background refresh thread
#         logger.info("Stopping background refresh")
#         print("Stopping background refresh...")
#         manager1.stop_auto_refresh()
#         logger.info("Test finished, cleanup complete")
#         print("Done.")

# if __name__ == "__main__":
#     main()