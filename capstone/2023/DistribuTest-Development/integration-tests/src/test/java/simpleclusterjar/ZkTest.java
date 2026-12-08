package simpleclusterjar;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

import command.*;
import edu.yu.cs.com3800.Message;
import edu.yu.cs.com3800.ZooKeeperPeerServer;
import edu.yu.cs.com3800.stage5.ZooKeeperPeerServerImpl;
import message.address.Address;
import message.impl.InetAddressImpl;
import org.junit.Assert;
import org.junit.Test;

import client.consumer.DTKafkaConsumer;
import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clusterconfig.Port.Protocol;
import clustermanagement.ClusterManager;
import logging.DTLogAggregator;
import logging.LogAggregator;
import message.ProxyMessage;
import manager.DTManager;

public class ZkTest {
        @Test
        public void test() {
                System.out.println("ZkTest");
                DTNodeConfig node1 = new DTNodeConfig("node1");
                node1.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node1.conf\""));
                DTNodeConfig node2 = new DTNodeConfig("node2");
                node2.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node2.conf\""));
                DTNodeConfig node3 = new DTNodeConfig("node3");
                node3.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node3.conf\""));

                DTNodeConfig node4 = new DTNodeConfig("node4");
                node4.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node4.conf\""));


                DTNodeConfig observer = new DTNodeConfig("observer");
                observer.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/observer.conf\""));

                node1.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node2.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node3.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node4.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));

                observer.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP),
                                new Port(8888, Protocol.TCP, 8888)));

                DTClusterConfig clusterConfig = new DTClusterConfig(Set.of(node1, node2, node3, node4, observer));

                ClusterManager clusterManager = new ClusterManager();
                clusterManager.configureGatewayService(9090, 3, 20);
                clusterManager.initializeCluster(clusterConfig);

        }

        @Test
        public void killLeaderTest() throws IOException, InterruptedException {

                System.setProperty("GATEWAY_HOST", "localhost");
                System.setProperty("GATEWAY_PORT", "9090");

                DTNodeConfig node1 = new DTNodeConfig("node1");
                node1.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node1.conf\""));
                DTNodeConfig node2 = new DTNodeConfig("node2");
                node2.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node2.conf\""));
                DTNodeConfig node3 = new DTNodeConfig("node3");
                node3.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node3.conf\""));

                DTNodeConfig node4 = new DTNodeConfig("node4");
                node4.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node4.conf\""));

                // TODO save this state in DTManager or Cluster manager
                Map<String, DTNodeConfig> configs = Map.of(
                        "node1", node1,
                        "node2", node2,
                        "node3", node3,
                        "node4", node4
                );

                DTNodeConfig observer = new DTNodeConfig("observer");
                observer.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/observer.conf\""));

                node1.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node2.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node3.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node4.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));

                observer.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP),
                        new Port(8888, Protocol.TCP, 8888)));

                DTClusterConfig clusterConfig = new DTClusterConfig(Set.of(node1, node2, node3, node4, observer));

                ClusterManager clusterManager = new ClusterManager();

                // gateway which exposes port on host machine to access the cluster network
                clusterManager.configureGatewayService(9090, 3, 200);

                // list of topics (topic = names) TODO maybe have a method to get topics from clusterConfig
                List<String> topics = List.of("node1", "node2", "node3", "node4", "observer");
                LogAggregator logAggregator = new DTLogAggregator(new DTKafkaConsumer(topics));

                CommandDispatcher commandDispatcher = new DTCommandDispatcher();

                DTManager manager = new DTManager(clusterConfig, clusterManager, logAggregator, commandDispatcher);

                // initialize cluster
                manager.start();
                try {

                        // create a proxy message to kill the leader
                        ProxyMessage killMessage = getKillMessage();

                        String firstLeader = getLeaderName(manager, false);

                        printLeader(firstLeader);

                        DTNodeConfig leader = configs.get(firstLeader);

                        // send the message to the leader
                        manager.sendCommand(killMessage, leader);

                         try {
                                 Thread.sleep(5000);
                         } catch (InterruptedException e) {
                                 e.printStackTrace();
                         }

                         manager.clearLogs();

                         String secondLeader = getLeaderName(manager, true);

                         printLeader(secondLeader);

                         Assert.assertNotEquals(firstLeader, secondLeader);
                } finally {
                         manager.stop();
                }
        }

        private void printLeader(String firstLeader) {
                System.out.println("\n=====================================");
                System.out.println("\tLeader: "+firstLeader);
                System.out.println("=====================================\n");
        }

        private ProxyMessage getKillMessage() {
                List<FilterCommand> killSelf = List.of(new FilterCommand(FilterAction.DROP,FilterTarget.SELF, 0));
                return new ProxyMessage(null, killSelf);
        }

        private ProxyMessage getKillWorkerMessage() {
                List<FilterCommand> killSelf = List.of(new FilterCommand(FilterAction.DROP,FilterTarget.RECEIVER, Message.MessageType.WORK.ordinal()));
                return new ProxyMessage(null, killSelf);
        }



        public String getLeaderName(DTManager manager, boolean afterCheckpoint) throws InterruptedException {
                List<String> leader = new ArrayList<>();
                while (leader.size() == 0) {
                        manager.aggregateLogs(afterCheckpoint);
                        leader = manager.getNodesWithState(1);
                        leader = new ArrayList<>(leader);
                        leader.remove("localhost");
                        leader.remove("0.0.0.0");
                        Thread.sleep(2000);
                }
                assert leader.size() == 1;
                return leader.get(0);
        }

        @Test
        public void killWorkerWithWork() throws IOException, InterruptedException {

                System.setProperty("GATEWAY_HOST", "localhost");
                System.setProperty("GATEWAY_PORT", "9090");

                DTNodeConfig node1 = new DTNodeConfig("node1");
                node1.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar " +
                                "/dt-artifacts/Zk.jar ./dt-artifacts/node1.conf\""));

                DTNodeConfig node2 = new DTNodeConfig("node2");
                node2.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node2.conf\""));
                DTNodeConfig node3 = new DTNodeConfig("node3");
                node3.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node3.conf\""));

                DTNodeConfig node4 = new DTNodeConfig("node4");
                node4.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/node4.conf\""));

                // TODO save this state in DTManager or Cluster manager
                Map<String, DTNodeConfig> configs = Map.of(
                        "node1", node1,
                        "node2", node2,
                        "node3", node3,
                        "node4", node4
                );

                // list of topics (topic = names) TODO maybe have a method to get topics from clusterConfig
                List<String> topics = List.of("node1", "node2", "node3", "node4", "observer");

                DTNodeConfig observer = new DTNodeConfig("observer");
                observer.addArgs(List.of(
                        "sh -c \"/dt-artifacts/run-rules.sh && java -jar /dt-artifacts/Zk.jar ./dt-artifacts/observer.conf\""));

                node1.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node2.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node3.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));
                node4.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP)));

                observer.addPorts(Set.of(new Port(9002, Protocol.TCP), new Port(9000, Protocol.UDP),
                        new Port(8888, Protocol.TCP, 8888)));

                DTClusterConfig clusterConfig = new DTClusterConfig(Set.of(node1, node2, node3, node4, observer));
                ClusterManager clusterManager = new ClusterManager();

                // gateway which exposes port on host machine to access the cluster network
                clusterManager.configureGatewayService(9090, 3, 200);
                LogAggregator logAggregator = new DTLogAggregator(new DTKafkaConsumer(topics));
                CommandDispatcher commandDispatcher = new DTCommandDispatcher();
                DTManager manager = new DTManager(clusterConfig, clusterManager, logAggregator, commandDispatcher);
                // initialize cluster
                manager.start();
                try {

                        // create a proxy message to kill the leader
                        ProxyMessage killWorkerMessage = getKillWorkerMessage();

                        String firstLeader = getLeaderName(manager, false);

                        DTNodeConfig leader = configs.get(firstLeader);

                        // send the message to the leader
                        manager.sendCommand(killWorkerMessage, leader);

                        manager.clearLogs();

                        List<String> nodeStates = manager.getNodesWithState(ZooKeeperPeerServer.ServerState.FOLLOWING.ordinal());

                        for(String node : nodeStates) {
                                System.out.println(node);
                        }

                } finally {
                         manager.stop();
                }
        }

}
