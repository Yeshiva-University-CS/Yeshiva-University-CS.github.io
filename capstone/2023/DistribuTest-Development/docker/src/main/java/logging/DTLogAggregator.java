package logging;

import client.consumer.DTConsumer;
import client.consumer.DTKafkaConsumer;
import message.kafka.KafkaMessage;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.util.*;

public class DTLogAggregator implements LogAggregator {

    private static final Logger logger = LogManager.getLogger(DTLogAggregator.class);

    private final DTConsumer<KafkaMessage> consumer;
    private final DTConsumer<KafkaMessage> globalConsumer;

    private final Map<String,KafkaMessage> logs = new HashMap<>();

    private long checkpoint = 0L;
    private long tempCheckpoint = 0L;

    public DTLogAggregator(DTConsumer<KafkaMessage> consumer) {
        this.consumer = consumer;
        this.globalConsumer = new DTKafkaConsumer(List.of("GLOBAL"));
    }

    @Override
    public void subscribe(String topic) {
        logger.info("Subscribing to topic {}", topic);
        this.consumer.subscribe(topic);
    }

    @Override
    public void subscribe(List<String> topics) {
        topics.forEach(this.consumer::subscribe);
    }

    @Override
    public synchronized void aggregateLogs(boolean afterCheckpoint) {
        logger.info("Aggregating logs...");
        ConsumerRecords<String, KafkaMessage> recs = this.globalConsumer.consume();
        Iterator<ConsumerRecord<String, KafkaMessage>> itr = recs.iterator();

        boolean foundCheckpoint = !afterCheckpoint;
        while (itr.hasNext()) {
            ConsumerRecord<String, KafkaMessage> record = itr.next();
            KafkaMessage kafkaMessage = record.value();

            if (!foundCheckpoint) {
                if(kafkaMessage.getIsSentinel()){
                    foundCheckpoint = true;
                }
                    continue;
            }

            String host = kafkaMessage.getSource().getHost();
            this.logs.put(host, kafkaMessage);
        }

        logger.info("Logs: {}", this.logs);
    }

    @Override
    public void clearLogs() {
        logger.info("Clearing logs...");
        this.checkpoint += this.tempCheckpoint;
        this.tempCheckpoint = 0L;
        this.logs.clear();
    }

    /**
     * Returns a list of addresses of the nodes that are in the given state.
     * @param state the state to filter by
     * @return a list of hostnames of the nodes that are in the given state
     */
    @Override
    public synchronized List<String> getAggregatedLogs(int state) {

        List<String> nodes = this.logs.values().stream()
                .filter(kMsg -> kMsg.getState() == state)
                .map(kMsg -> kMsg.getSource().getHost())
                .toList();

        logger.info("Nodes with state {}: {}", state, nodes);
        return nodes;
    }

    @Override
    public void close() {
        this.consumer.close();
        this.globalConsumer.close();
    }
}
