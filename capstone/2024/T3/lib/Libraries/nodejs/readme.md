# Observability Library Code for Nodejs

This is where you will find the nodejs library code for the obsrevability framework. To use the library, copy the files into your project (you dont need to copy MockKafka unless you want to use it for testing). In your application you can initalize an EventManager object like so:
```
// You can skip the machineId parameter and a random one will be assigned
const eventManager = new EventManager(kafkaProducer, machineId);
```

Then you can send your application metrics via the EventManager.send() method like so:
```
eventManager.sendEvent(poolId, {
    eventId,
    eventKey: "handler_start",
    eventValue: Date.now()
});
```
You should create an immutable poolId string that can be used to identify your service. For example, the poolId of the market value calculator is "MarketValueCalculator". The eventId key (long) is used to aggregate events together. For example, my handler_start and handler_end event will be agregated by the event processor to find the handler_duration so they must have the same eventId. 


You can also use one of the pre-built metric loggers:
```
eventManager.send1SecondCPUUsage(poolId);
        
eventManager.sendMemoryUsage(poolId);
```
