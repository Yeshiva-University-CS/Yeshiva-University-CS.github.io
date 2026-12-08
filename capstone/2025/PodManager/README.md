# Pod Manager

Pod Manager is a FastAPI-based service that manages pods. It serves as a layer between a node manager service and individual application containers, providing deployment, monitoring, and lifecycle management for containerized applications.

## Core Functionalities

### 1. Pod Deployment
Pod Manager provides an API endpoint (`/deploy`) that accepts deployment requests and creates Pods based on the specified parameters:

- Establishes WebSocket connections for real-time communication with pods
- Manages the deployment lifecycle with status updates

### 2. Pod Lifecycle Management
The system supports the complete lifecycle of managed containers:

- **Start**: Brings up stopped containers via the `/start` endpoint
- **Stop**: Gracefully terminates running containers via the `/stop` endpoint
- **Status Tracking**: Maintains and reports the current state of each pod

### 3. Real-time Communication
Pod Manager uses WebSockets for bidirectional communication with pods:

- WebSocket connections allow real-time status updates from pods
- Commands can be sent to pods for lifecycle management operations
- Metrics data is collected and forwarded to the node manager

### 4. Metrics Collection
The system collects and forwards resource usage metrics:

- CPU utilization percentage
- Memory usage (RAM in GB)
- Reports metrics to the node manager

## Error Handling and Recovery Strategies

### Reconnection Strategy
Pod Manager implements a sophisticated reconnection strategy for handling WebSocket disconnects:

**Exponential Backoff:**
- Starts with a 1-second delay before the first reconnection attempt
- Doubles the delay after each failed attempt (exponential backoff)
- Makes up to 5 reconnection attempts before giving up

**Container Management on Failure:**
- Checks if client containers are still running after failed reconnections to the pod
- Gracefully stops any orphaned containers (with a 10-second timeout)
- Updates the pod status to "stopped" in the database

**Automatic Rescheduling:**
- Notifies the node manager when reconnection attempts fail
- Sends a reschedule request with the original pod configuration
- Preserves the pod's resource requirements and replica count

### Edge Case Handling

**Pod Already Exists:**
- Detects and handles cases where a pod with the same name already exists
- Restarts existing pods instead of creating duplicates
- Updates status accordingly in the database

**Missing Pods in Database:**
- Gracefully handles cases where a pod ID exists but is not found in the database
- Logs appropriate error messages and prevents reconnection attempts

**Network Connection Issues:**
- Gracefully handles connection issues when communicating with the node manager
- Implements proper error logging for debugging connectivity problems

## Integration Points

- Communicates with a Node Manager service for service scheduling and metrics reporting
- Uses Docker SDK for container management
- Stores pod information in a SQLite database for persistence

The application is designed with a clean architecture following dependency injection patterns, making components testable and maintainable while providing robust error handling and recovery mechanisms.