package client.consumer;

import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.serialization.StringDeserializer;

import message.kafka.KafkaMessage;
import message.kafka.KafkaMessageDeserializer;

import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.Properties;

public class DTKafkaConsumer implements DTConsumer<KafkaMessage> {
    private final KafkaConsumer<String, KafkaMessage> consumer;

    public DTKafkaConsumer(List<String> topics) {
        // Create and populate properties object
        Properties p = new Properties();
        p.setProperty(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, "0.0.0.0:9093");
        p.setProperty(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        p.setProperty(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, KafkaMessageDeserializer.class.getName());
        p.setProperty(ConsumerConfig.GROUP_ID_CONFIG, "Proxy-Group-ID-1");// TODO do the proxies need dif groupID??
        p.setProperty(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest");
        p.setProperty(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, "false");
        // Create consumer
        this.consumer = new KafkaConsumer<String, KafkaMessage>(p);
        // Subscribe to topic(s)
        this.consumer.subscribe(topics);
    }

    public ConsumerRecords<String, KafkaMessage> consume() {
        this.consumer.assignment().forEach(topic -> this.consumer.seek(topic, 0));
        // Poll and Consume records
        return consumer.poll(Duration.ofMillis(1000)); // Adjust wait time if necessary
    }

    @Override
    public void subscribe(String topic) {
        this.consumer.subscribe(Arrays.asList(topic));
    }

    @Override
    public void close() {
        this.consumer.close();
    }
}
