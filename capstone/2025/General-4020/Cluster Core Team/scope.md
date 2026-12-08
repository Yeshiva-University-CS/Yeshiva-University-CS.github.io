# Cluster Core Team Scope

## Project Description
The Cluster Manager manages a cluster of worker nodes. The system is responsible for maintaining the state of the cluster, tracking worker nodes, and allowing the user to deploy, start, and stop services on worker nodes. The system will also be responsible for scheduling the services on worker nodes, ensuring that each service has enough resources to successfully run. The user will interact with the system through a web interface to view the state of the cluster and through a Web API to start and stop services.

## Project Objectives
- Maintain cluster state
- Track worker nodes using heartbeats
- Provide a user interface to display cluster state
- Allow the user to start and stop services on worker nodes from the command line

## Features
- **User Interface:** a web interface to display the state of the cluster
- **Heartbeats:** worker nodes send heartbeats to the cluster manager to indicate they are alive, and communicate information about current resource usage
- **Cluster State:** the cluster manager maintains the state of the cluster
- **Service Management:** the user can deploy, start, and stop services on worker nodes using an API
- **Scheduler:** the cluster manager schedules services on worker nodes, and reschedules as appropirate in case of failures or machine overloading
- **Highly Available:** multiple instances of the control plane will be running to ensure high availability

## Use Cases
- **Deploy Service:** the user can deploy a service to worker nodes
    - As seen in the [Deploy Service](workflow.md#deploy-service) workflow diagram, the user can deploy a service to worker nodes. The user will provide the service and the expected resources needed to run the service. The cluster manager will then schedule the service on worker nodes that have enough resources to run the service by selecting worker nodes, and updating the cluster state. Each worker will be watching for updates to the cluster state and will start the service when it is scheduled on that worker node.
- **Start Service:** the user can start a service on the worker nodes
    - As seen in the [Start Service](workflow.md#start-service) workflow diagram, the user can start a service on the worker nodes. The user will tell the cluster manager which service to start, and, provided it has been deployed, the cluster manager will update the cluster state to indicate the service is running. The worker node will be told to start the service, and it will forward that message to the Execution Team's Pod Manager.
- **Stop Service:** the user can stop a service on the worker nodes
    - As seen in the [Stop Service](workflow.md#stop-service) workflow diagram, the user can stop a service on the worker nodes. The user will tell the cluster manager which service to stop, and, provided it is running, the cluster manager will update the cluster state to indicate the service is stopped. The worker node will be notified and will forward the message to the Execution Team's Pod Manager to stop the service.
- **Display Cluster State:** the cluster manager maintains the state of the cluster
    - As seen in the [Display Cluster State](workflow.md#maintain-cluster-state) workflow diagram, the cluster manager maintains the state of the cluster. Each pod will inform the worker node it is currently running on about its current resource usage. The worker node will then inform the cluster manager about the resource usage, and the cluster manager will then update the cluster state with the resource usage of each worker node. Finally, the dashboard will display the current state of the cluster.

## Error Cases
- **Node Failure:** if a worker node fails to send a heartbeat, the cluster manager will mark the worker node as failed and reschedule the services assigned to that worker node. When the node restarts, the cluster manager will update the cluster state and will schedule future services on that worker node.
- **Control Plane Node Failure:** if one of the control nodes fails, the other control plane nodes will take over, run a new leader election, and continue to manage the cluster.