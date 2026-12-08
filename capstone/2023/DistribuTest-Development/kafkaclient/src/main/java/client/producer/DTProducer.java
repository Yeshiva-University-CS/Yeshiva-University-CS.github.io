package client.producer;

import message.kafka.KafkaMessage;

public interface DTProducer {

    void sendMessage(String topic, KafkaMessage message);
    void close();
}
