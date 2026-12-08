package composegenerator;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import composegenerator.components.DockerNetwork;
import org.junit.Test;

import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clusterconfig.Port.Protocol;
import composegenerator.components.DockerService;

public class DockerComposeGeneratorTest {
    @Test
    public void test() {
        DTNodeConfig node1 = new DTNodeConfig("node1");
        DTNodeConfig node2 = new DTNodeConfig("node2");
        DTNodeConfig node3 = new DTNodeConfig("node3");

        node1.addArgs(List.of("java", "-jar", "/build/Main.jar", node1.getName()));
        node2.addArgs(List.of("java", "-jar", "/build/Main.jar", node2.getName()));
        node3.addArgs(List.of("java", "-jar", "/build/Main.jar", node3.getName()));

        Set<DTNodeConfig> nodeConfigs = new HashSet<>();
        nodeConfigs.add(node1);
        nodeConfigs.add(node2);
        nodeConfigs.add(node3);

        DTClusterConfig cluster = new DTClusterConfig(nodeConfigs);

        cluster.addPortsToAll(Set.of(
                new Port(8080, Protocol.TCP),
                new Port(8081, Protocol.TCP),
                new Port(8082, Protocol.TCP)));

        cluster.addEnvVarsToAll(Map.of("ENV_VAR_1", "value1", "ENV_VAR_2", "value2"));

        DockerNetwork network = new DockerNetwork("zoo-net")
                .setDriver("bridge");

        List<DockerService> services = new ArrayList<>();
        for (DTNodeConfig nodeConfig : cluster.getNodeConfigs()) {
            DockerService service = new DockerService(nodeConfig.getName());
            service.setContainerName(nodeConfig.getName());
            service.setImage("ourimage");
            for (Port port : nodeConfig.getPorts()) {
                if (port.hasExposedPort()){
                    service.addPort(port.getPortNumber() + ":" + port.getExposedPort());
                    continue;
                }
                service.addPort(String.valueOf(port.getPortNumber()));
            }
            nodeConfig.getEnvVars().forEach(service::addEnvironmentVariable);
            service.addField("cap_add", List.of("NET_ADMIN", "NET_RAW"));
            service.addField("volumes", List.of("../dt-artifacts:/build"));
            service.addField("command", nodeConfig.getArgs());
            service.addNetwork(network);
            services.add(service);
        }

        DockerService dtGateway = new DockerService("dt-gateway");
        dtGateway.setContainerName("dt-gateway");
        dtGateway.setImage("ourimage");
        dtGateway.addPort("9090:9090");
        dtGateway.addEnvironmentVariable("DT_GATEWAY_PORT", "9090");
        dtGateway.addEnvironmentVariable("DT_GATEWAY_RETRY_TIMEOUT_SECONDS", "3");
        dtGateway.addEnvironmentVariable("DT_GATEWAY_RETRY_COUNT", "20");
        dtGateway.addField("volumes", List.of("../dt-artifacts:/dt-artifacts"));
        dtGateway.addField("command", List.of("java", "-jar", "/dt-artifacts/Gateway.jar", "Main"));
        dtGateway.addNetwork(network);

        services.add(dtGateway);

                new DockerComposeGenerator()
                .setVersion("3.1")
                .addServices(services)
                .addNetwork(network)
                .generate();

    }
}
