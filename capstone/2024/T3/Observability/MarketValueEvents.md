# Market Value Events

| Chart Name                                     | Chart Type            | Notes                                                                                |   |   |
|------------------------------------------------|-----------------------|--------------------------------------------------------------------------------------|---|---|
| Price Updates per Second                       | timeseries line chart | Group rows by timestamp with 1 second granularity                                    |   |   |
| Client holding updates per second              | timeseries line chart | Group rows by timestamp with 1 second granularity                                    |   |   |
| Market value updates per second                | timeseries line chart | Group rows by timestamp with 1 second granularity                                    |   |   |
| Average Price update handler duration          | timeseries line chart | Group rows by timestamp with 1 second granularity. Aggregate value with AVG function |   |   |
| Average Client holding update handler duration | timeseries line chart | Group rows by timestamp with 1 second granularity. Aggregate value with AVG function |   |   |
| Workload distribution                          | pie chart             | Group rows by machineId and agregate with COUNT                                      |   |   |
| CPU usage (per machine)                       | timeseries line chart with one line per machine | Group by machine. Plot CPU usage over time                  |   |   |


## TODO
- Play around with adding kafka partitions and multiple consumers
- Dead letter queue- look into how to log when exceptions are thrown in the lirabry code.
- put sme thought into compacted topics
- test swarm deployment
- test price library
- postgres connector
- include KUI in observability compose