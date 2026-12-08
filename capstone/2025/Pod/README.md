# Pod Service

The Pod is a service responsible for managing and monitoring containerized applications. It acts as a bridge between the Pod Manager and Docker client containers, allowing for remote deployment, management, and monitoring.

## Overview

The Pod service connects to a central Pod Manager via WebSockets and to a message queue system via RabbitMQ. It provides real-time container lifecycle management and metrics collection capabilities, with robust error handling and reconnection strategies.

## Main Components

### Container Manager

The ContainerManager is responsible for all Docker-related operations:

- Container creation, starting, stopping, and restarting
- Status checking and container existence validation
- Real-time metrics collection (CPU, memory usage)

### WebSocket Client

The WebSocketClient maintains a persistent connection to the central Pod Manager:

- Receives deployment and management commands
- Sends container status updates and metrics
- Implements reconnection logic with exponential backoff

### RabbitMQ Consumer

The RabbitMQConsumer processes requests from a message queue:

- Consumes HTTP requests from a queue
- Processes requests through the HTTP client and forwards request to the client
- Sends responses back to reply queues
- Handles connection failures with automatic reconnection

### HTTP Client

The HTTPClient handles HTTP communication with the containerized services:

- Processes various HTTP methods (GET, POST, PUT, DELETE)
- Supports configurable timeout and retry policies
- Handles request failures gracefully

## Key Features

1. **Container Lifecycle Management**:
   - Create containers from Docker images
   - Start, stop, restart, and monitor containers
   - Check container status and existence

2. **Real-time Metrics Collection**:
   - CPU usage percentage monitoring
   - Memory usage tracking
   - Metrics reporting to Pod Manager

3. **Remote Command Processing**:
   - Deployment of new containers
   - Status checking and updates
   - Container operation commands (stop, start, restart)

4. **HTTP Request Proxying**:
   - Process HTTP requests for containerized services
   - Support for different HTTP methods
   - Configurable retry policies and timeout handling

## Error Handling and Reconnection Strategies

### WebSocket Reconnection

The WebSocket client implements a sophisticated reconnection strategy:

- **Exponential Backoff**: Reconnection delay increases exponentially after each failed attempt
- **Maximum Retries**: Configurable maximum number of reconnection attempts (default: 10)
- **Jitter**: Random delay variation to prevent thundering herd problems
- **Reconnection Caps**: Maximum delay cap to prevent excessive waits (default: 60 seconds)

### RabbitMQ Error Handling

The RabbitMQ consumer handles connection errors with:

- **Automatic Reconnection**: Attempts to reconnect after connection failures
- **Message Processing Safety**: Uses message acknowledgment to ensure messages are processed
- **Robust Message Handling**: Catches and logs exceptions during message processing

### Container Operation Error Handling

The ContainerManager implements comprehensive error handling:

- **Container Not Found**: Graceful handling when containers don't exist
- **API Errors**: Catching and logging Docker API errors
- **Image Not Found**: Proper error reporting when Docker images aren't available
