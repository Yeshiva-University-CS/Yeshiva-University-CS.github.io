# demo-zookeeper-proxy-cluster

## Main Driver Class
```
edu/yu/cs/distributed/capstone/proxy/ProxyDriver.java
```

## Structure

```
edu/yu/cs/distributed/capstone/proxy

    - defines proxy server and driver
    
    - /connection
        - Defines connections and connection managment 
        - /notifications
            - Defines notification actions and state 
            
    - /filter
        - defines filtering
        
    - /tcp 
        - TCP specific proxy server
        - /connection
            - TCP specific connection
        - /filter 
            - TCP specific filter
            
    - /zookeeper
        - Zookeeper specific notifications and message format    
```


# Proxies

## TCP
```
edu/yu/cs/distributed/capstone/proxy/tcp/TCPProxy.java
```
Uses ``` edu/yu/cs/distributed/capstone/proxy/tcp/connection ``` package to establish connections

### TCP Connection Manager

```
edu/yu/cs/distributed/capstone/proxy/tcp/connection/TCPConnectionManager.java
```

Right now it just starts a connection, but it can eventually keep track of them

### TCP Connection
```
edu/yu/cs/distributed/capstone/proxy/tcp/connection/TCPConnection.java
```
Establishes an exchange between the proxies node and the client trying to connect to the node


### TCP Exchange
```
edu/yu/cs/distributed/capstone/proxy/tcp/connection/TCPExchange.java
```

Handles the input and output streams of a connection

```
Connection {

    Exchange {
        node.inputStream() -> client.outPutStream()
    }
    
    Exchange {
        client.inputStream() -> node.outPutStream()
    }
}
```

### Control Flow

<p align="center">
  <img src="/img/controlflow.png" width="500" />
</p>