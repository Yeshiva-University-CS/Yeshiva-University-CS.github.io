package client.consumer; /**
 * Run this class before producer.ProducerTest. Then run producer.ProducerTest.
 * The producer.Producer's message should show up in the consumer.ConsumerTest Run Window.
 */

import message.kafka.KafkaMessage;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;

import java.util.ArrayList;
import java.util.List;

public class ConsumerTest {
    public static void main(String[] args) {
        DTKafkaConsumer c = new DTKafkaConsumer(new ArrayList<String>(List.of(new String[]{"Topic1", "Topic2"})));
        while(true){
            ConsumerRecords<String, KafkaMessage> recs = c.consume();//waits 1 second before returning - if nothing it returns an empty list

            // How to process a consumer.Consumer Record List:
            for (ConsumerRecord<String, KafkaMessage> record : recs) {
                System.out.println("Received new record: \nMessage is:\n " + record.value());
             }
        }
    }
}
