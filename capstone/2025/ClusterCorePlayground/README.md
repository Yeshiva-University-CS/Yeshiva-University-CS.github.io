Compose Up: docker compose -f docker-compose-cp.yml up --force-recreate --build

Compose Down: docker compose -f docker-compose-cp.yml down --volumes --remove-orphans

This is for the control plane. Make sure to switch the file to docker-compose-worker.yml for the workers


# etcd Key Structure Overview

This document outlines the hierarchical key structure used in etcd for managing services, nodes, and their associated metrics. The structure provides a clear mapping for each key, its value, and how they are organized in the system.

## **Cluster Manager**

The cluster manager organizes different states of services and nodes:
```
/nodes
│   └── /node<name>
│       ├── /deploy_requested
│       │   └── <KEY: unique service id> || <VALUE: service instance obj>
│       ├── /deployed
│       │   └── <KEY: unique service id> || <VALUE: service instance obj>
│       ├── /start_requested
│       │   └── <KEY: unique service id> || <VALUE: service instance obj>
│       ├── /started
│       │   └── <KEY: unique service id> || <VALUE: service instance obj>
│       ├── /stop_requested
│       │   └── <KEY: unique service id> || <VALUE: service instance obj>
│       └── /stopped
│           └── <KEY: unique service id> || <VALUE: service instance obj>
```


### **Key Description**

- **`/nodes/node<n>`**: Represents a specific node in the cluster.
- **`/deploy_requested`**, **`/deployed`**, **`/start_requested`**, **`/started`**, **`/stop_requested`**, **`/stopped`**: Represents the states of services with associated unique service IDs.

---

## **Services**

The services section manages the service names and their associated details.

```
/services
└── /<service_name>
    └── <KEY: unique service name> || <VALUE: service instance obj>
```


### **Key Description**

- **`/services/<service_name>`**: Represents a unique service with its service name as the key and a service object value.

---

## **Node Metrics**

The node metrics provide detailed usage statistics, including CPU, RAM, disk usage, and heartbeat information for each service instance on a node.

```
/nodes
└── /node<name>
    └── /service_metrics
        └── <KEY: unique service id> || <VALUE: Resources object>
    └── /node_metrics
        └── KEY: /current_usage || <VALUE: Resources object>
        └── KEY: /specs || <VALUE: Resources object>
        └── KEY: /booked_resources || <VALUE: Resources object>
```

### **Key Description**

- **`/Nodes/node<n>`**: Represents a specific node.
- **`/service_metrics/<id>`**: Represents an individual service instance with its metrics.
- **`/node_metrics/current_usage`**: Contains the resource usage metrics such as CPU, RAM, disk usage, for the node.
- **`/node_metrics/specs`**: Contains the specs such as CPU, RAM, disk usage, for the machine.
- **`/node_metrics/booked_resources`**: Contains information about the booked resources (by services deployed or deploy_requested) such as CPU, RAM, disk usage, for the node.

---

## **Example Structure in etcd**

To provide a clearer understanding, here's an example of what the key structure might look like:

```
/nodes
├── /node1
    └── /node_metrics
        └── KEY: /current_usage || VALUE:
        {"cpu": 0, "ram": 0, "disk": 0}
        └── KEY: /specs || VALUE:
        {"cpu": 8, "ram": 15, "disk": 97}
        └── KEY: /booked_resources || VALUE:
        {"cpu": 4, "ram": 8, "disk": 10}

├── /node2
    └── /node_metrics
        └── KEY: /current_usage || VALUE:
        {"cpu": 2, "ram": 3, "disk": 53}
        └── KEY: /specs || VALUE:
        {"cpu": 4, "ram": 8, "disk": 5}
        └── KEY: /booked_resources || VALUE:
        {"cpu": 1, "ram": 2, "disk": 50}
    └── /started
        └── KEY: website.com-node2-1 || VALUE:
        {"unique_id": "website.com-node2-1",
        "status": "started",
        "service_name": "website.com",
        "image_url": "//dkfkfngfngngfj",
        "number_of_replicas": 1,
        "requested_resources": {
            "cpu": 1,
            "ram": 2,
            "disk": 50
        }
    }


/services
└── /website.com
    └── KEY: "website.com-node2-1" || VALUE:
    {"unique_id": "website.com-node2-1",
        "status": "started",
        "service_name": "website.com",
        "image_url": "//dkfkfngfngngfj",
        "number_of_replicas": 1,
        "requested_resources": {
            "cpu": 1,
            "ram": 2,
            "disk": 50
        }
    }

```
---

## **Summary**

This structure is designed to organize services, nodes, and their metrics in a clear and easily accessible way. By leveraging a hierarchical key structure, it enables efficient tracking of service states, node statuses, and resource utilization.

Feel free to adjust or expand on this structure based on your specific use case. This setup ensures that each service and node is easily identifiable and their metrics are systematically recorded.
