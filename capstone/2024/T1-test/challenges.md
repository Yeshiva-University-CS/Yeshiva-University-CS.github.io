# Challenges

## Load Balancing
- Due to the fact that there is no cap on the number of clients that can register with the Trade Service, the requests coming in from the clients will need to be handled smartly and efficiently.
- Distributing the system allows for the implementation of load-balancing mechanisms to distribute incoming trade data requests across multiple servers evenly. This prevents any single server from being overwhelmed, ensuring optimal performance and responsiveness for clients.
- In our system, clients will be subscribed to their stocks. The stock blotter will receive the trade updates from a sharded database. Each shard will have two nodes, and the system will balance the load of requests between these nodes.
- A round-robin mechanism will be used to determine which node to route the request to.

## Node Restart
- In the event of failure of a node in the database that keeps track of each client's stock subscriptions, a new node will be spun up.
- This is done to allow the system to maintain high throughput, even under unfortunate circumstances such as failure.
- The solution is to grab the client portfolio from the database provided by T2, and subsequently subscribe to the Kafka queue for updates. Once the node has successfully restarted, the load balancer will be able to route requests to it.

## Subscription Management (is this really distributed?)
- As a result of the system dynamically subscribing clients to the stocks that they own, an efficient approach is demanded.
- Of course, the system cannot subscribe all clients to all stocks, and the system must not keep "dead" stocks in the client's subscription.

## Client Reconnection
- In the event the client gets disconnected from the services providing the stock price updates or the trade updates (due to network issues, client-side errors, or server failures), the client will need to be reconnected.
- A heartbeat mechanism or keep-alive messages between clients and servers will detect client disconnections proactively. If the server stops receiving heartbeats from a client within a specified timeout period, it assumes the client has disconnected and triggers the reconnection process.
- In the event the client goes down, the client will request the prices of their stocks at the time they are reconnected and receive updates starting from that timestamp. The same process will be done for the client's portfolio of stock holdings.

## Dynamic Sharding (tentatively, maybe make this Phase Two for Load Balancing)
- As more and more clients join the service, each shard will have more load it is responsible for. By auto-sharding, new shards are made to avoid the issue of fewer shards being tasked with too much work.
- Implementing auto-sharding allows the system to dynamically redistribute workload among shards based on certain criteria, such as shard size or load, ensuring optimal performance and resource utilization.
- The user will provide the number of shards they would like to start with, and in the event more shards are needed the system will re-distribute the data into more shards.
- ClientIDs will be hashed and sharded based on the modulus of this hash. The divisor will act as the number of shards.

## Client Closing Connection for Server Side Event
- Regarding the client closing connection to the server, see [StackOverflow - Closing SSE](https://stackoverflow.com/questions/6534572/how-to-close-a-server-sent-events-connection-on-the-server). We can listen for an "on-error", in which case we will kill the connection and stop sending updates until a new connection is requested (see below).
- In the event the client opens a new connection (e.g., on a new device), the client will send a new HTTP GET request to establish the connection between Client and the Server.
