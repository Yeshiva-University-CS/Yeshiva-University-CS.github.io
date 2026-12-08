package client.producer;

import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.serialization.StringSerializer;

import message.kafka.KafkaMessage;
import message.kafka.KafkaMessageSerializer;

import java.util.Properties;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

public class DTKafkaProducer implements DTProducer {
    private final KafkaProducer<String, KafkaMessage> producer;
    private final ExecutorService service;

    public DTKafkaProducer() {
        // set the Kafka configurations
        Properties properties = new Properties();
        properties.put("bootstrap.servers", "kafka:29094");
        properties.put("key.serializer", StringSerializer.class.getName());
        properties.put("value.serializer", KafkaMessageSerializer.class.getName());

        // create the Kafka producer
        this.producer = new KafkaProducer<>(properties);

        // create the pool
        this.service = Executors.newCachedThreadPool();
    }

    @Override
    public void sendMessage(String topic, KafkaMessage message) {
        service.execute(new MessageProduction(producer, topic, message));
        service.execute(new MessageProduction(producer, "GLOBAL", message));
    }

    @Override
    public void close() {

        service.shutdown();
        try {
            // May need to adjust timeout if message load is large
            if (!service.awaitTermination(800, TimeUnit.MILLISECONDS)) {
                service.shutdownNow();
            }
        } catch (InterruptedException e) {
            service.shutdownNow();
        }
        producer.close();
    }

    static class MessageProduction implements Runnable {
        private final KafkaProducer<String, KafkaMessage> producer;
        private final String topic;
        private final KafkaMessage msg;

        public MessageProduction(KafkaProducer<String, KafkaMessage> producer, String topic, KafkaMessage msg) {
            this.producer = producer;
            this.topic = topic;
            this.msg = msg;
        }

        public void run() {
            producer.send(new ProducerRecord<>(topic, msg));
        }
    }
}