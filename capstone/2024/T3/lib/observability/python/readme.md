# Observability Library Code for Python

This is where you will find the python library code for the obsrevability framework. To use the library, copy the EventManager.py file into your project. In your application you can initalize an EventManager object like so:
```
// You can skip the machineId parameter and a random one will be assigned
const eventManager = new EventManager(kafka_producer, machineId);
```

Then you can send your application metrics via the EventManager.send_event() method like so:
```
eventManager.send_event(poolId, {
    eventId: eventId,
    eventKey: "handler_start",
    eventValue: time.now()
});
```
You should create an immutable poolId string that can be used to identify your service. For example, the poolId of the market value calculator is "MarketValueCalculator". The eventId key (long) is used to aggregate events together. For example, my handler_start and handler_end event will be agregated by the event processor to find the handler_duration so they must have the same eventId. 


You can also use one of the pre-built metric loggers:
```
eventManager.send_cpu_usage(poolId);
        
eventManager.send_memory_usage(poolId);
```
