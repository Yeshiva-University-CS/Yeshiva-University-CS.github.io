package client.producer;

import message.address.Address;
import message.impl.InetAddressImpl;
import message.kafka.KafkaMessage;

/**
 * Example of how to use the producer.Producer Class.
 * To test if the producer and consumer are working first run the
 * consumer.ConsumerTest class and then this one.
 * Check back to the consumer.ConsumerTest Run Console. The producer's message
 * should appear.
 */

public class ProducerTest {
    public static void main(String[] args) {
        DTKafkaProducer p = new DTKafkaProducer();
        Address source = new InetAddressImpl()
                .setHost("source-host")
                .setPort(1);
        Address destination = new InetAddressImpl()
                .setHost("destination-host")
                .setPort(2);
        int state = 1;
        KafkaMessage message = new KafkaMessage(source, destination, state, 0); //IDK what message type should be
        p.sendMessage("Topic1", message);// Passed on my Machine
        p.close();
    }
}
