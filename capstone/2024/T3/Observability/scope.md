# Observability Framework
Based on the research of M. Usman et al. "Survey on Observability of Distributed Edge & Container-Based Microservices"

## Scope

We will create a system to ingest and analyze monitoring data to provide observability across the Trade Server application. We will also provide a framework for systems in the Trade Server application to hook into the observability system. The observability system will collect logs, metrics, and traces which will allow operations teams to quickly learn what is happening within the application infrastructure. These insights will prevent extended outages and during an outage it will enable quicker recovery. 

### Logs
The observability framework will collect log messages from systems in the Trade Server application. These log messages will be dumped in an Elastic Search database which will allow for quick searching and text retreival. Furthermore, logs will be indexed by node, log level, and ordered by timestamp. When problems arise in the system operations teams can analyze the logs to troubleshoot the code and figure out where the problem occured.  

### Metrics
The observability framework will collect metrics which are structured messages in the form: (timestamp, name of component, label of metric, value of metric). Metrics are used to give the operations teams a sense of the performance of the system at various granulatiries. Metrics also describe system performance and enable operations teams to ensure that they are hitting their Service Level Agreements (SLAs). Metrics will be stored in a timeseries database. 

### Traces
The observability framework will provide the tools for components in the application to log when they receive, make, or forward requests. The observability framework will collate this data to provide operations teams with traces of the requests as they pass through the system. Enabling operations teams to view the way requests are passing through the system will allow these team members to gain deeper insights into the causality of the microservice calls. This also allows them to profile the system and detect bottlenecks.


## Roadmap
The core of this system are the three kafka topics that will be ingesting data from across the Trade Server application: logs topic, metrics topic, traces topic. 

With the tree topics up and running we will make the Kafka sink connectors to load the data from the topics to the respective databses. The logs topic will dump into an elastic DB, the metrics will dump into a KDB and the traces will dump to **UNDECIDED**. 

Once all the data is being persisted in the appropriate databases we will provide the analytics process that will subscribe to three topics and will provide the operations team a unified view of health trends of the system. The analytics process will also look out for anomolies in the logs, metrics, and traces.

Lastly, we will provide an anomolies alert kafka topic where the analytics process will publish anomoies to. Operations teams will subscribe to this topic to be alerted to anomolous behavior of the system.  
