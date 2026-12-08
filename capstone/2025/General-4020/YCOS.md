# **Custom Container Orchestration System**
## **Project Overview**
This capstone project focuses on **distributed system challenges**, emphasizing **high availability, fault tolerance, workload distribution**, and **observability**. The goal is to build a **container orchestration system** that enables users to:
- **Deploy and manage containerized web services** across multiple worker nodes.
- **Dynamically distribute deployments and workloads** while ensuring resilience to node failures.
- **Recover from failures** by automatically rescheduling services.
- **Provide observability** through **logging** and **system monitoring**.
- **Allow users to interact programmatically with the system** either via a CLI or a web-based API.
<br/><br/>

---

## **📌 System Components & Responsibilities**
The project is divided into **two teams**:
1. **Cluster Core Team** – Responsible for **cluster control, scheduling, and node observability**.
2. **Execution Team** – Responsible for **container execution, networking, and container observability**.
<br/><br/>

---

## **📌 1. Cluster Management**
**Purpose:** Maintain cluster state, track worker nodes, and ensure high availability.  
**Team:** Cluster Core Team

**Responsibilities:**
- Design and maintain the **Cluster Manager**.
- Implement **node registration and heartbeat tracking**.
- Ensure **concurrent Cluster Manager instances operate without conflicts**.

### **📌 Milestone 1: Node Registration & Health Monitoring**
- Worker nodes register with the **Cluster Manager** upon startup.
- The **Cluster Manager** maintains a **registry of active nodes**.
- Nodes send **heartbeat signals** to indicate availability.
- If a node fails to respond within a threshold, it is marked as **unavailable**.

### **📌 Milestone 2: High Availability & Stateless Operation**
- Ensure **multiple instances of the Cluster Manager can operate concurrently** without conflict.
- Design the system to avoid **single points of failure** in cluster management.
- If a Cluster Manager instance fails, the system must **continue operating without disruption**.
<br/><br/>   

---

## **📌 2. Workload Scheduling**
**Purpose:** Assign workloads to worker nodes and handle rescheduling decisions.  
**Team:** Cluster Core Team

**Responsibilities:**
- Implement **CLI or Web API** for deployment and container management requests.
- Implement a **Scheduler** to assign services to nodes.
- Implement **load-aware scheduling** that dynamically reschedules services by determining when they need to be moved, restarted, or stopped.

### **📌 Milestone 1: Service Deployment & Scheduling**
- Users request service deployment (e.g., "Deploy container with 3 replicas") via **CLI or Web API**.
- The **Scheduler** assigns services to worker nodes based on availability.
- **Containers are preloaded onto the assigned nodes** but **not yet started**.
- Users issue a `start` command via **CLI or Web API** to launch services, and relevant nodes are notified.
- Users issue a `stop` command via **CLI or Web API** to stop services, and relevant nodes are notified.

### **📌 Milestone 2: Load Awareness, Failure Recovery & Rescheduling**
- **Detect failed nodes and reschedule workloads** to available nodes.
- **Monitor node load** to proactively balance workloads.
- **Decide which containers to stop, start, or migrate** based on system state.
- Implement **data consistency mechanisms** to prevent conflicting scheduling decisions in a distributed setup.
<br/><br/>   

---

## **📌 3. Service Execution & Container Management**
**Purpose:** Act on the instructions provided by the Scheduler.  
**Team:** Execution Team

**Responsibilities:**
- Implement the **start and stop mechanisms** for services.
- Execute **scheduled workloads** using **containerd**.
- Carry out **rescheduling decisions** as directed by the Scheduler.

### **📌 Milestone 1: Service Execution**
- **Start and stop containers** on worker nodes based on Scheduler decisions.
- **Configure container runtimes** according to deployment configurations.
- **Send container status updates** to be displayed on the Web dashboard.

### **📌 Milestone 2: Container usage updates**
- Send **real-time container usage updates** to be displayed on the Web dashboard.
<br/><br/>

---

## **📌 4. Request Routing & Service Communication**
**Purpose:** Route incoming client traffic to the proper services, and ensure seamless communication of the results back to the client.  
**Team:** Execution Team

**Responsibilities:**
- Implement **dynamic request routing** to running service instances.
- Implement **failure-aware request handling**.

### **📌 Milestone 1: Reliable Request Routing**
- Incoming requests are dynamically **routed to active service instances**.
- The system ensures that **failed services do not receive traffic**.
- Enable **real-time service discovery** for newly added replicas and services.

### **📌 Milestone 2: Adaptive Routing & Fault Tolerance**
- Optimize **fault detection** mechanisms to ensure **resilient message routing**, handling network and node failures to **prevent request loss**.
<br/><br/>

---

## **📌 5. Observability & Web Dashboard**
**Purpose:** Provide real-time monitoring of worker nodes, container statuses, and resource usage.  
**Team:** Cluster Core Team

**Responsibilities:**
- Develop the **browser-based dashboard** for cluster visualization.
- Implement **real-time updates**.
- Integrate **resource tracking** for nodes and containers.

### **📌 Milestone 1: Node & Container Visualization**
- Display **worker nodes**, their health status, and assigned deployments.
- Show **running containers** and their current status (Running, Stopped, Failed).
- Display updated **CPU/memory usage** on a node level (manual refresh).

### **📌 Milestone 2: Real-Time Metrics & Logs**
- Integrate **real-time container resource usage** (CPU, memory, network I/O).
- Integrate with the **log system** to allow per-container log views.
<br/><br/>

---

## **📌 (6. Log Capture and Access)**
**Purpose:** Capture logs, enable remote log tailing, and store logs for future analysis.  
**Team:** Execution Team

**Responsibilities:**
- Implement **log collection from all containers**.
- Provide **real-time log tailing functionality** via the Web dashboard.
- Store **historical logs** for later retrieval and analysis.

### **📌 Milestone 1: Log Streaming & Remote Access**
- Capture **stdout** and **stderr** logs from all containers.
- Ensure logs remain accessible even if a container is stopped or crashes.
- Store logs in a **searchable system** for long-term access.

### **📌 Milestone 2: Persistent Logging & Analysis**
- Enable **real-time log tailing**, accessible remotely via the Web dashboard.
<br/><br/>

