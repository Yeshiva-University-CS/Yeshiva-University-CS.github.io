package manager;

import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clustermanagement.Node;
import command.CommandDispatcher;
import clustermanagement.ClusterManager;
import command.FilterAction;
import command.FilterCommand;
import command.FilterTarget;
import logging.LogAggregator;
import message.ProxyMessage;
import message.address.Address;
import message.impl.InetAddressImpl;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.common.TopicPartition;
import org.junit.After;
import org.junit.Assert;
import org.junit.Before;
import org.junit.Test;

import java.io.*;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.*;


public class DTManagerTest {

    DTNodeConfig node1 = new DTNodeConfig("node1");
    DTNodeConfig node2 = new DTNodeConfig("node2");

    @After
    public void cleanup() throws IOException {
        Path path = Path.of("src/test/resources/log-test-data-node");
        Files.deleteIfExists(path);
    }

    @Before
    public void setup() throws IOException {
        Path path = Path.of("src/test/resources/log-test-data-node");
        Files.createFile(path);
        populateFile(path, "node 1");
        populateFile(path, "node 2");
    }

    private void populateFile(Path path, String node) throws IOException {
        for (int i = 0; i < 100; i++) {
            String msg = "Hello from " + node;
            Files.write(path, msg.getBytes(), StandardOpenOption.APPEND);
        }
    }

    @Test
    public void DTManagerAPITest() throws IOException {


        node1.addArgs(List.of("java", "-jar", "/dt-artifacts/Main.jar", node1.getName()));
        node2.addArgs(List.of("java", "-jar", "/dt-artifacts/Main.jar", node2.getName()));

        Set<DTNodeConfig> nodeConfigs = new HashSet<>();
        nodeConfigs.add(node1);
        nodeConfigs.add(node2);

        DTClusterConfig cluster = new DTClusterConfig(nodeConfigs);

        cluster.addPortsToAll(
                Set.of(
                        new Port(8080, Port.Protocol.TCP),
                        new Port(8081, Port.Protocol.TCP),
                        new Port(8082, Port.Protocol.TCP)));

        cluster.addEnvVarsToAll(Map.of("ENV_VAR_1", "value1", "ENV_VAR_2", "value2"));

        ClusterManager clusterManager = new ClusterManagerStub();
        CommandDispatcherStub commandDispatcher = new CommandDispatcherStub();

        LogAggregator logAggregator = new DTLogAggregatorStub();

        DTManager manager = new DTManager(
                cluster,
                clusterManager,
                logAggregator,
                commandDispatcher);

        manager.start();

        ProxyMessage dropMessage = new ProxyMessage(null,
                List.of(new FilterCommand(FilterAction.DROP, FilterTarget.SELF,0)));

        manager.sendCommand(dropMessage, node1);

        ProxyMessage acceptMessage = new ProxyMessage(null,
                List.of(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0)));

        manager.sendCommand(acceptMessage, node1);

        String topic = manager.getNode(node1).getKafkaTopic();
        manager.listen(topic);

        // Aggregate logs
        manager.aggregateLogs(false);

        List<String> nodes = manager.getNodesWithState(1);
        Assert.assertEquals(5, nodes.size());
        manager.clearLogs();

        nodes = manager.getNodesWithState(1);
        Assert.assertEquals(0, nodes.size());

        manager.stop();
    }

    class CommandDispatcherStub implements CommandDispatcher {
        @Override
        public void send(ProxyMessage message, Address address) {

        }
    }

    class DTLogAggregatorStub implements LogAggregator {

        private final List<String> topics;
        private final List<String> logs;


        public DTLogAggregatorStub() {
            this.logs = new ArrayList<>();
            this.topics = new ArrayList<>();
        }

        @Override
        public void subscribe(String topic) {
            this.topics.add(topic);
        }

        @Override
        public void subscribe(List<String> topics) {
            this.topics.addAll(topics);
        }

        @Override
        public void aggregateLogs(boolean afterCheckpoint) {
            Map<TopicPartition, List<ConsumerRecord<String, String>>> records = new HashMap<>();

            for (String topic : topics) {
                TopicPartition partition = new TopicPartition(topic, 0);
                List<ConsumerRecord<String, String>> partitionRecords = new ArrayList<>();
                for (int i = 0; i < 5; i++) {
                    ConsumerRecord<String, String> record =
                            new ConsumerRecord<>(topic, 0, 0, "key", "value-"+i);
                    partitionRecords.add(record);
                }
                records.put(partition, partitionRecords);
            }
            ConsumerRecords<String,String> recs = new ConsumerRecords<>(records);

            for (ConsumerRecord<String, String> record : recs) {
                logs.add(record.value());
            }

        }

        @Override
        public void clearLogs() {
            logs.clear();
        }

        @Override
        public List<String> getAggregatedLogs(int state) {
            return logs;
        }

        @Override
        public void close() {}
    }

    class ClusterManagerStub extends ClusterManager {
        @Override
        public boolean initializeCluster(DTClusterConfig cluster) {
            return true;
        }

        public Map<DTNodeConfig, String> getLogReceivers() {
            String proxy1TopicName = "node1-proxy";
            String proxy2TopicName = "node2-proxy";
            return Map.of(node1, proxy1TopicName,
                    node2, proxy2TopicName);
        }

        @Override
        public Map<DTNodeConfig, Node> getNodes(){
            Address proxyAddr1 = new InetAddressImpl()
                    .setHost("localhost")
                    .setPort(9000);

            Node nodeOne = new Node("proxy1-topic", proxyAddr1, node1);
            Address proxyAddr2 = new InetAddressImpl()
                    .setHost("localhost")
                    .setPort(9000);

            Node nodeTwo = new Node("proxy2-topic", proxyAddr2, node2);

            return Map.of(node1, nodeOne,
                    node2, nodeTwo);
        }

        @Override
        public boolean terminateCluster() {
            return true;
        }
    }
}
