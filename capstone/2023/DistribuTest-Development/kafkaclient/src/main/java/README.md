# A few notes

## Topics
 - Upon startup of the Kafka service a topic per proxy is created. The name of each of these topics is literally the node name (from DTNodeConfig)
 - These topics have partition and replication factors of 1 (may need to adjust if failiures are noticed)
## Producer
 - A proxy can produce messages to a specific topic by simply creating a producer object and invoking `producer.sendMessage("Topic-Name", "Message")`
 - When you are done with producing messages don't forget to call `producer.close()`
 - The Producer has been implemented to be asynchronous via the Java Executor service. For now the thread pool uses 10 threads - feel free to change that (since these are IO operations we could benefit from more threads possibly)
 - A code example of how to use the Producer is in `ProducerTest.java`
## Consumer
 - The Consumer Class enables you to consume messages. Just construct one and pass in the topics you want to subscribe/consume from. Then just call `consumer.consume()`.
 - For now all Consumers created will have the same Group-ID. I'm not sure if that would mae a problem or not. צריך עיון :)
 - Also, the consumer waits a second for new messages to show up - if this is too slow we can change that.
 - Since `consume()` returns a list of KafkaRecords that would require any code processing those records to have the kafka-clients dependency - so that may need to be added to the parent pow. Alternatively, we can just return a list of the string messages instead. whichever is fine by me.
 - A code example of how to use the Consumer is in `ConsumerTest.java`
