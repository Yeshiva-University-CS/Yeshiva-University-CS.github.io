package logging;

import client.consumer.DTConsumer;
import message.impl.InetAddressImpl;
import message.kafka.KafkaMessage;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.common.TopicPartition;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.Assert.*;

public class DTLogAggregatorTest {

    private static final Logger logger = LogManager.getLogger(DTLogAggregatorTest.class);

    @Test
    public void testDTLogAggregator() {
        LogAggregator aggregator = new DTLogAggregator(new ConsumerStub());

        List<String> topics = List.of("Topic1", "Topic2", "Topic3");

        aggregator.subscribe(topics);
        aggregator.aggregateLogs(false);

        List<String> nodes = aggregator.getAggregatedLogs(1);
        assertEquals(1, nodes.size());
        aggregator.aggregateLogs(false);
        nodes = aggregator.getAggregatedLogs(2);
        assertEquals(1, nodes.size());
        aggregator.clearLogs();
    }

    @Test
    public void testDTLogAggregatorClearingLogs() {
        LogAggregator aggregator = new DTLogAggregator(new ConsumerStub());

        List<String> topics = List.of("Topic1", "Topic2", "Topic3");

        aggregator.subscribe(topics);
        aggregator.aggregateLogs(false);


        List<String> nodes = aggregator.getAggregatedLogs(1);
        assertEquals(1, nodes.size());
        aggregator.clearLogs();
        aggregator.aggregateLogs(false);
        nodes = aggregator.getAggregatedLogs(1);
        assertEquals(1, nodes.size());
        aggregator.clearLogs();
    }


    static class ConsumerStub implements DTConsumer<KafkaMessage> {

        List<String> topics = new ArrayList<>();

        @Override
        public ConsumerRecords<String, KafkaMessage> consume() {
            Map<TopicPartition, List<ConsumerRecord<String, KafkaMessage>>> records = new HashMap<>();

            for (String topic : topics) {

                TopicPartition partition = new TopicPartition(topic, 0);

                List<ConsumerRecord<String, KafkaMessage>> partitionRecords = new ArrayList<>();

                for (int i = 0; i < 5; i++) {
                    ConsumerRecord<String, KafkaMessage> record =
                            new ConsumerRecord<>(topic, 0, 0, "key",
                                    new KafkaMessage(
                                            new InetAddressImpl().setHost("src"+ i),
                                            new InetAddressImpl().setHost("dst"+ i),
                                            i,
                                            0//IDK what this should be
                                    ));
                    partitionRecords.add(record);
                }
                records.put(partition, partitionRecords);
            }
            return new ConsumerRecords<>(records);
        }

        @Override
        public void subscribe(String topic) {
            topics.add(topic);
        }

        @Override
        public void close() {}
    }
}