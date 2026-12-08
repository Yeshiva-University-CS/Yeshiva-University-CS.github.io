package client.consumer;

import org.apache.kafka.clients.consumer.ConsumerRecords;

public interface DTConsumer<T> {

    ConsumerRecords<String,T> consume();
    void subscribe(String topic);
    void close();
}
