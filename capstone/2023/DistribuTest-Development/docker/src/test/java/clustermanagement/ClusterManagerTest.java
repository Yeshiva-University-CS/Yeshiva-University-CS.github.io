package clustermanagement;

import static org.junit.Assert.assertTrue;

import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.junit.Test;

import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clusterconfig.Port.Protocol;

public class ClusterManagerTest {
    @Test
    public void test() throws InterruptedException {
        DTNodeConfig node1 = new DTNodeConfig("node1");
        DTNodeConfig node2 = new DTNodeConfig("node2");
        DTNodeConfig node3 = new DTNodeConfig("node3");

        node1.addArgs(List.of("java", "-jar", "/dt-artifacts/Main.jar", node1.getName()));
        node2.addArgs(List.of("java", "-jar", "/dt-artifacts/Main.jar", node2.getName()));
        node3.addArgs(List.of("java", "-jar", "/dt-artifacts/Main.jar", node3.getName()));

        Set<DTNodeConfig> nodeConfigs = new HashSet<>();
        nodeConfigs.add(node1);
        nodeConfigs.add(node2);
        nodeConfigs.add(node3);

        DTClusterConfig cluster = new DTClusterConfig(nodeConfigs);

        node1.addPorts(Set.of(
                new Port(8080, Protocol.TCP, 9090),
                new Port(8081, Protocol.TCP),
                new Port(8082, Protocol.TCP)));

        node2.addPorts(Set.of(
                new Port(8080, Protocol.TCP),
                new Port(8081, Protocol.TCP),
                new Port(8082, Protocol.TCP)));

        node3.addPorts(Set.of(
                new Port(8080, Protocol.TCP),
                new Port(8081, Protocol.TCP),
                new Port(8082, Protocol.TCP)));

        cluster.addEnvVarsToAll(Map.of("ENV_VAR_1", "value1", "ENV_VAR_2", "value2"));

        ClusterManager clusterInitializer = new ClusterManager();
        clusterInitializer.configureGatewayService(9060, 3, 20);

        assertTrue(clusterInitializer.initializeCluster(cluster));
//        Thread.sleep(5000);
        assertTrue(clusterInitializer.terminateCluster());
    }
}
