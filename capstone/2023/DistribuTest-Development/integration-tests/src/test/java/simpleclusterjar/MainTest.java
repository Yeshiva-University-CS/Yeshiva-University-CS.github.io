package simpleclusterjar;

import static org.junit.Assert.assertTrue;

import java.util.List;
import java.util.Set;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.junit.Ignore;
import org.junit.Test;

import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clusterconfig.Port.Protocol;
import clustermanagement.ClusterManager;
import client.consumer.DTKafkaConsumer;
import message.kafka.KafkaMessage;

public class MainTest {

        @Test
        public void testMain() throws InterruptedException {
                DTNodeConfig node1 = new DTNodeConfig("node1");
                node1.addArgs(
                                List.of("sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Test.jar node1 node2 node3\""));
                DTNodeConfig node2 = new DTNodeConfig("node2");
                node2.addArgs(
                                List.of("sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Test.jar node2 node1 node3\""));
                DTNodeConfig node3 = new DTNodeConfig("node3");
                node3.addArgs(
                                List.of("sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Test.jar node3 node1 node2\""));

                node1.addPorts(Set.of(new Port(9002, Protocol.TCP, 9090), new Port(9003, Protocol.UDP)));
                node2.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9003, Protocol.UDP)));
                node3.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9003, Protocol.UDP)));

                DTClusterConfig cluster = new DTClusterConfig(Set.of(node1, node2, node3));

                // cluster.addPortsToAll(Set.of(new Port(9002, Protocol.TCP), new Port(9003,
                // Protocol.UDP)));

                ClusterManager clusterManager = new ClusterManager();
                clusterManager.configureGatewayService(9090, 3, 20);
                assertTrue(clusterManager.initializeCluster(cluster));

                DTKafkaConsumer consumer = new DTKafkaConsumer(List.of("node1", "node2", "node3"));
                while (true) {
                        ConsumerRecords<String, KafkaMessage> recs = consumer.consume();
                        for (ConsumerRecord<String, KafkaMessage> rec : recs) {
                                System.out.println("Received message from " + rec.key());
                                System.out.println("Message: " + rec.value());
                        }
                }

        }
}
