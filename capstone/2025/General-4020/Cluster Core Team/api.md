# API Documentation

> The API will be used to interact with the cluster manager.

## Configuration Service

The configuration service returns all of the configuration information needed by services throughout the system. 

### Get the configuration

The endpoint for retrieving the configuration is `{HA Proxy IP Address}:8002/getConfiguration/` 

Right now, this is the cofiguration being used throughout the system:
```
{
    "control_plane_machine": {
            "name": "machine_1",
            "ip": "192.168.8.101"
    },
    "workers": [
        {
            "name": "node1",
            "ip": "192.168.8.111"
        },
        {
            "name": "node2",
            "ip": "192.168.8.112"
        },
        {
            "name": "node3",
            "ip": "192.168.8.113"
        },
        {
            "name": "node4",
            "ip": "192.168.8.114"
        },
        {
            "name": "node5",
            "ip": "192.168.8.115"
        },
        {
            "name": "node6",
            "ip": "192.168.8.116"
        },
        {
            "name": "node7",
            "ip": "192.168.8.117"
        },
        {
            "name": "node8",
            "ip": "192.168.8.118"
        },
        {
            "name": "node9",
            "ip": "192.168.8.119"
        },
        {
            "name": "node10",
            "ip": "192.168.8.120"
        }, 
        {
            "name": "node11",
            "ip": "192.168.8.121"
        }, 
        {
            "name": "node12",
            "ip": "192.168.8.122"
        }
    ],
    "backend_type": "etcd",
    "service_to_port": {
        "etcd": 2379,
        "pod_manager": 8000,
        "pod_manager_mock": 8000,
        "api_gateway": 8001,
        "config_service": 8002,
        "cp_heartbeat": 8003,
        "node_manager": 8004,
        "worker_heartbeat": 8005
    }
}
```


## Cluster Manager

The Cluster Manager API provides endpoints for deploying, managing, and monitoring tasks across worker nodes.

### API Gateway

#### Deploy Task

Deploys a new task to a worker node.

- **URL:** `/api/services/deploy`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "service_name": "nginx",
    "image_url": "nginx",
    "number_of_replicas": 2,
    "requested_resources": {
        "cpu": 3,
        "ram": 1,
        "disk":1
    }
  }
    ```

#### Start Task

Starts a task on a worker node.

- **URL:** `/api/services/start/{service_name}`
- **Method:** `POST`

#### Stop Task

Stops a task on a worker node.

- **URL:** `/api/services/stop/{service_name}`
- **Method:** `POST`

#### Deployment Failed

Notify the API Gateway that the deployment of a particular sevice instance on a node failed.

- **URL:** `/api/services/deployment_failed/{service_instance_id}`
- **Method:** `POST`

#### User Request

Serves as an endpoint for user requests to their services (Used by the Execution team).

- **URL:** `/api/user/request/{service_name}`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "serviceDetails": {"serviceName": "user-service"},
    "httpRequest": {
        "method": "POST",
        "path": "/api/users",
        "port": 8080,
        "queryParams": {"version": "1.0", "debug": "true"},
        "headers": {
            "Content-Type": "application/json",
            "Authorization": "Bearer token123",
            "X-Request-ID": "req-123-456-789",
        },
        "body": {"name": "John Doe", "email": "john.doe@example.com", "role": "admin"},
        "timeout": 10000,
        "retryPolicy": {
            "maxRetries": 3,
            "retryInterval": 1000,
            "retryStatusCodes": [408, 429, 500, 502, 503, 504],
        },
    },
  }
    ```

### Node Manager

#### Deploy Service

The API Gateway requests that a service instance be deployed on this worker (it gets forwarded to the Pod Manager).

- **URL:** `/services/deploy`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "unique_id": "nginx-node2-1",
    "status": "None",
    "service_name": "nginx",
    "image_url": "nginx",
    "number_of_replicas": 2,
    "requested_resources": {
        "cpu": 3,
        "ram": 1,
        "disk":1
    }
  }
    ```

#### Start Service

The API Gateway requests that a service instance be started on this node (it gets forwarded to the Pod Manager).

- **URL:** `/services/start`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "unique_id": "nginx-node2-1",
    "status": "Deployed",
    "service_name": "nginx",
    "image_url": "nginx",
    "number_of_replicas": 2,
    "requested_resources": {
        "cpu": 3,
        "ram": 1,
        "disk":1
    }
  }
    ```

#### Stop Service

The API Gateway requests that a service instance be started on this node (it gets forwarded to the Pod Manager).

- **URL:** `/services/start`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "unique_id": "nginx-node2-1",
    "status": "Deployed",
    "service_name": "nginx",
    "image_url": "nginx",
    "number_of_replicas": 2,
    "requested_resources": {
        "cpu": 3,
        "ram": 1,
        "disk":1
    }
  }
    ```


  ## Heartbeat System

The Heartbeat System consists of two components: the Worker Node Heartbeat service that runs on each worker node, and the Cluster Manager Heartbeat service that runs on the control plane.

### Cluster Manager Heartbeat

The Cluster Manager Heartbeat service receives heartbeats from worker nodes and tracks their health status.

#### Receive Heartbeat

Receives resource usage data from a worker node.

- **URL:** `/heartbeat`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "node_id": "node1",
    "current_usage": {
      "cpu": 2,
      "ram": 4,
      "disk": 10
    }
  }
  ```
- **Response:**
  ```json
  {
    "status": "success",
    "message": "Heartbeat received for node1"
  }
  ```

#### Get Node Status

Retrieves the current status of all worker nodes.

- **URL:** `/nodes/status`
- **Method:** `GET`
- **Response:**
  ```json
  {
    "nodes": {
      "node1": {
        "status": "HEALTHY",
        "last_seen": "2023-05-15T12:34:56Z",
        "current_usage": {
          "cpu": 2,
          "ram": 4,
          "disk": 10
        }
      },
      "node2": {
        "status": "DISCONNECTED",
        "last_seen": "2023-05-15T11:22:33Z"
      }
    }
  }
  ```

#### Mark Worker Dead

Manually mark a worker node as dead.

- **URL:** `/workers/mark-dead`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "worker_id": "node1"
  }
  ```
- **Response:**
  ```json
  {
    "message": "Worker node1 marked as dead"
  }
  ```
  
### Worker Node Heartbeat

The Worker Node Heartbeat service runs on each worker node and sends periodic heartbeats to the Cluster Manager.

#### Send Heartbeat

The Worker Node Heartbeat service automatically sends heartbeats to the Cluster Manager at regular intervals (typically every 10-30 seconds). The heartbeat includes:

- Node ID
- Current resource usage (CPU, RAM, disk)

The heartbeat data is sent to the Cluster Manager's `/heartbeat` endpoint.

#### Resource Measurement

The Worker Node Heartbeat service measures actual system resource usage:

- CPU: Number of cores currently in use
- RAM: Amount of memory currently in use (in GB)
- Disk: Amount of disk space currently in use (in GB)

All measurements are converted to integers before being sent to the Cluster Manager.
