# **Distributed System Challenges**  

## **Use Cases and Reasons for Going Distributed**  

- **Scalability:** Handling multiple user job requests and ensuring efficient workload distribution across worker nodes requires a distributed architecture to scale resources dynamically.  
- **Fault Tolerance:** Distributing jobs across multiple worker nodes ensures uninterrupted job execution and protects against single points of failure. If a pod or worker node goes down, jobs can be reassigned.  
- **High Availability:** Ensuring continuous system operation even in the face of failures requires distributing cluster management, job scheduling, and worker node monitoring across multiple instances.  
- **Load Balancing:** Dynamically distributing workloads across worker nodes prevents overloading any single node and ensures efficient resource utilization.  

## **Going Distributed Addresses These Issues:**  

1. **Scalability**  
   - By distributing job execution across multiple worker nodes, we can horizontally scale the system to handle increasing numbers of concurrent jobs.  
   - Worker nodes dynamically register with the Cluster Manager and retrieve configuration from the config server, allowing seamless scaling without manual intervention.  

2. **Fault Tolerance**  
   - Distributing workloads across multiple worker nodes introduces redundancy and failure isolation.  
   - If a pod fails, the scheduler restarts it on a different node. If a worker node becomes unavailable, the Cluster Manager redistributes its jobs to healthy nodes.  

3. **High Availability**  
   - The Cluster Manager runs in a distributed mode to prevent single points of failure.  
   - etcd is deployed as a distributed cluster to ensure continuous storage availability, even if a node fails.  

4. **Load Balancing**  
   - By distributing jobs across worker nodes based on resource availability (CPU, RAM, etc.), we can prevent overload on individual nodes.  
   - Worker nodes subscribe to etcd watchers to detect job changes dynamically, eliminating the need for excessive polling.  

## **Challenges That Result from Going Distributed:**  

1. **Reliable Heartbeat Tracking and Efficient Failure Detection**  
   - Worker nodes must send heartbeats at regular intervals to indicate they are still active.  
   - Temporary network failures may cause false positives, incorrectly marking nodes as unavailable.  
   - Other services must discover failures and react appropriately to them.

2. **Efficient Job Status Updates from Pods**  
   - Pods must communicate only with their assigned worker node, which then forwards job updates to the Cluster Manager.  
   - Ensuring reliable, low-latency job status reporting while minimizing unnecessary network traffic is a key challenge.  

3. **Scaling etcd for Large Deployments**  
   - Frequent heartbeat updates and job status changes can overload etcd, impacting system performance.  
   - Without optimization, excessive reads and writes can slow down worker node status tracking.  

4. **Automatic Job Redistribution on Worker Failure**  
   - When a worker node fails, its jobs must be reassigned to other nodes.  
   - Detecting failure quickly and rescheduling jobs without causing inconsistencies requires careful coordination.  

5. **Preventing Cluster Overload from Frequent Heartbeats**  
   - If every worker node continuously sends heartbeats at a high frequency, the Cluster Manager and etcd may become overloaded.  
   - High-frequency heartbeats can lead to excessive network traffic and unnecessary storage usage.  

6. **Security and Authentication**  
   - Unauthorized nodes could attempt to send fake heartbeats or job updates, disrupting job execution.  
   - Ensuring that only authenticated worker nodes and pods communicate with the Cluster Manager is crucial.  

7. **Dynamic Auto-Scaling**  
   - Worker nodes currently require manual registration with the Cluster Manager.  
   - Implementing automatic worker registration and job redistribution as nodes join or leave the system introduces additional complexity.  

8.  **Control Plane Machine Failure** 
   - The control plane coordinates all of the activity of the Cluster Core Team's components.
   - If a control plane node goes down, the system must continue to work as expected.

## **Proposed Solutions to Distributed Challenges**  

1. **Reliable Heartbeat Tracking**  
   - Implement a **grace period** before marking nodes as unavailable.  
   - Introduce **retry mechanisms** to handle temporary network failures.  

2. **Efficient Job Status Updates from Pods**  
   - Use a **worker-side API** (`POST /pod-status`) to collect job updates from pods.  
   - Forward **only critical job status changes** (`POST /job-status`) to the Cluster Manager to reduce traffic.  

3. **Scaling etcd for Large Deployments**  
   - Implement **batch writes** to reduce frequent individual updates.  
   - Use **caching (Redis)** to store frequently accessed worker node data.  
   - Periodically **clean up stale worker entries** in etcd.  

4. **Automatic Job Redistribution on Worker Failure**  
   - Introduce a **leader election mechanism** to decide which CP replica should run the autoscheduler.
   - Implement autoscheduler to look for node failures and redistribute the jobs to other workers across the cluster.

5. **Preventing Cluster Overload from Frequent Heartbeats**  
   - Reduce heartbeat frequency based on worker activity levels.  
   - Store only active worker nodes in etcd and remove stale records to reduce storage overhead.  

6. **Security and Authentication**  
   - Require JWT authentication for worker nodes and pods to ensure secure communication.  
   - Use TLS encryption to protect API endpoints from unauthorized access.  

7. **Dynamic Auto-Scaling**  
   - Allow the scheduler to dynamically adjust job assignments as new nodes join or leave the system.  

8.  **Control Plane Machine Failure** 
   - Various control plane actions are made atomic.
   - No state is stored locally.


## **Phase Two Enhancements**  

1. **Job Reassignment on Worker Failure**  
   - Initially, jobs running on failed worker nodes are not automatically reassigned.  
   - In Phase 2, we implemented job redistribution mechanisms to ensure that jobs can be seamlessly reassigned when a node failure is detected.  

2. **Authentication and Security Enhancements**  
   - While security is not the primary focus of the initial phase, Phase 2 will introduce stricter authentication mechanisms, including API key validation for worker nodes and mandatory TLS encryption for all communications.  

3. **Full Dynamic Scaling Support**  
   - Phase 2 implemented an auto-scaling mechanism where worker nodes can dynamically join or leave the system, and the Cluster Manager will automatically adjust job assignments accordingly.

4. **Replication of the Control Plane**
   - We replicated the control plane
   - All services are stateless, so can run on any or all of the control plane instances.
   - The autoscheduler can only run on one replica so we implemented leader election and have the autoscheduler only run on the leader.

Ensuring these enhancements will further improve the resilience, security, and efficiency of the system while maintaining scalability and high availability.

