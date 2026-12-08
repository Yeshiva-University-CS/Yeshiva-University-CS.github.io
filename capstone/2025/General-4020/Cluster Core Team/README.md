# Cluster Core Team

**Team Members:** Noam Mayerfeld, Avi Linzer, Yosef Teitelbaum, ET Dubin, Avi Bernstein

## Project Plan

- [Scope and Use Cases](scope.md)
- [Distributed System Challenges](challenges.md)
- [Workflow Diagrams (BPMN)](workflow.md)
- [Software Architecture Diagrams (C4)](architecture.md)
- [Tools & Technologies](technologies.md)

## Installation and Usage Guide

- [Installation Instructions](installation.md)
- [API and Usage Documentation](api.md)

## Overview
The goal of this project is a service that will allow end users to run services on our distributed cluster service.  The system has been split into two parts: the Cluster Core and the Execution.
**Cluster Core** focuses on management of the underlying cluster as well as providing functionality for end users to deploy, start, and stop their services.  It also includes a dashboard that allows end users to visualize various pieces of state of the cluster and its services.
**Execution** focuses on the actual running of the requested services on our cluster.  Once a worker receives a request to start a service, that service must actually be started on worker node(s), and every request to that service must be properly routed through the cluster.  Logs must be managed as well.

## Cluster Core Overview
The cluster core has a couple of different components.  Some implement the actual workflows required to deploy, start, or stop services, whereas some provide the underlying pieces required to implement those workflows.  
- Storage
  - In order to provide all its functionality, it needs an underlying persistent storage that will be able to handle the volume of traffic and provide the functionality required by each other component.  For this, we have chosen to use the same underlying technology that Kubernetes does, ETCD.
  - ETCD is also used by our system for leader election amongst the control plane nodes.
- Configuration Service
  - In order for each machine to communicate with the others in the cluster, as well as to be aware of other important variables, we have created a service it can contact which will provide it with all of the necessary information to store upon initialization that it can use to configure itself.
- Heartbeat System
  - The Heartbeat System consists of two components: a Worker Node Heartbeat service running on each worker node and a Cluster Manager Heartbeat service running on the control plane.
  - The Worker Node Heartbeat service measures actual system resource usage (CPU, RAM, disk) and sends this data to the Cluster Manager at regular intervals.
  - The Cluster Manager Heartbeat service receives these heartbeats, tracks node health status, and stores this information in etcd.
  - When a node fails to send heartbeats for a configurable period (default 30 seconds), it's marked as disconnected.
  - The API Gateway's dynamic scheduler uses this health and resource information to make intelligent decisions about service placement and failover.
  - The Dashboard uses heartbeat data to provide real-time visualizations of cluster health and resource utilization.
- API Gateway
  - This service implements the deploy, start, and stop workflows.
    - **Static Scheduler:** When a user requests to deploy a service, that will be assigned to various worker nodes, and those nodes will be notified to deploy the service.
    - When a user requests to start a service, the nodes on which it has been deployed will be notified to start that service.
    - When a user requests to stop a service, the nodes on which it has been deployed will be notified to stop that service.
    - **Dynamic Scheduler:** The dynamic scheduler (iteration two of the system) will monitor worker node usage stats.  When usage is too high, it will replicate a service onto an additional node to ease the workload.  Additionally, it will work with the heartbeat service and react to failure detection, reassigning services from a failed node or process to a new one.
- Node Manager
  - This service runs on each worker node, serving as a node's connection to the outside world.  It receives deploy/start/stop requests from the API Gateway which it forwards to the Pod Manager, and provides a change status method to allow the Pod Manager to communicate with etcd.
