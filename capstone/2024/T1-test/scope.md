# Scope

We provide the key client facing elements to our distributed trading system. We enable new user registration and provide real-time updates to holdings, prices, and various other metrics. Our system is distributed and resilient.

Clients view the data as a table, with each row representing the client's holdings of a particular stock.

## Scenarios

Scenario: User registers for the application

- Given the user is on the webpage
- And has never registered for the application before
- When the user inputs a clientId and initial balance
- And clicks the register button
- Then the user should see a confirmation message

Scenario: User registers for the application

- Given the user is on the webpage
- And has already registered for the application before
- When the user inputs a clientId and initial balance
- And clicks the register button
- Then the user should see a rejection message

Scenario: User views their portfolio

- Given the user has made a trade before
- When the user supplies their clientId
- Then the user should see a table of their holdings and various associated metrics

### Error Cases

Scenario: Client disconnects from Portfolio node

- Given the user is connected to a node
- And is receiving streaming updates
- When the client is disconnected
- Then the client will be reconnected to a new node

Scenario: Load Balancer leader disconnects

- Given other servers are connected to the cluster
- And a majority of servers are available
- When the leader disconnects
- Then another server will see that the leader's ephemeral node disappeared

Scenario: Portfolio node's load breaches threshold

- Given a server is responding to many clients
- Or streaming updates for a large number of stocks
- When the node's load breaches 90%
- Then the node will notify the SLB leader
- And the leader will trigger a new server
- And the overloaded server will kick off the largest resource consumer
- And the overloaded server will notify the LB leader of its new available capacity

## Service Design

- Smart Load Balancer
  - The SLB is comprised of a cluster of nodes, of which the leader forwards client requests to available server nodes
  - The cluster allows for high availability and resilience
  - The cluster uses ZooKeeper to take care of leader election, consistency, and membership
  - The leader also forwards registration requests to @T2's transaction service
  - In case a server is overloaded, the leader will notify a listening process that it should join the cluster to service clients
- Client Portfolio Service
  - Each node maintains client connections, streaming price and portfolio updates to the connected clients
  - Each node notifies the SLB leader of its available resources, similar to the [Mesos resource allocation algorithm](https://mesos.apache.org/documentation/latest/architecture/)
  - When a node receives its first client conenction, it retrieves subscribes for all client updates from the Kafka Transaction Topic
    - It then retreives the client's holdings from the Client Portfolio MongoDB table
      - In case of conflict, the Kafka information is followed
    - It then retrieves the most recent prices for the new stocks from the Stock Price Service
    - It then combines the data and returns it to the client
    - It then streams future updates to the client, via Server-Side Events
- Stock Price Service
  - Serves as a cache for most recent prices
- Kafka
  - Trade Topic
  - Price Topic
- MongoDB
  - @T2 maintains a table which serves as the persistent record of client holdings
  - We connect the table to a Kafka topic via [Change Streams](https://www.mongodb.com/basics/change-streams)

#### Questions

- When a new LB node is elected, how are requests routed to the new server?
- How can CPS nodes subscribe and unsubscribe on a per price basis?
- Ditto for per consumer basis
