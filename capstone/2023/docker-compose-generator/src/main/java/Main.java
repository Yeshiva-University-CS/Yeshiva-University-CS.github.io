import java.util.List;
import java.util.Map;

import docker.components.DockerNetwork;
import docker.components.DockerService;
import docker.DockerComposeGenerator;

public class Main {

    public static void main(String[] args) {
        String version = "3.1";

        String p1 = "proxy1";
        String p2 = "proxy2";
        String p3 = "proxy3";

        String z1 = "zoo1";
        String z2 = "zoo2";
        String z3 = "zoo3";

        Map buildContext = Map.of("context", "./demo-pull-build-startcontainer");

        final String zookeeperImage = "zookeeper";

        final String PS_SERVER_PORT = "PS_SERVER_PORT";
        final String PS_SERVER_HOST = "PS_SERVER_HOST";
        final String LE_SERVER_PORT = "LE_SERVER_PORT";
        final String LE_SERVER_HOST = "LE_SERVER_HOST";
        final String ZOO_SERVER = "ZOO_SERVER";

        final String ZOO_MY_ID = "ZOO_MY_ID";
        final String ZOO_SERVERS = "ZOO_SERVERS";
        final String zooServers = "server.1=proxy1:9000:9001 server.2=proxy2:9010:9011 server.3=proxy3:9020:9021";

        DockerService proxy1, proxy2, proxy3;
        DockerService zoo1, zoo2, zoo3;


        DockerNetwork dockerNet = new DockerNetwork("zoo-net").setDriver("host");

        proxy1 = new DockerService(p1)
                .setHost(p1)
                .setContainerName(p1)
                .setBuildContext(buildContext)
                .addPorts(List.of("9000:9000", "9001:9001"))
                .addEnvironmentVariables(
                        Map.of(
                                PS_SERVER_PORT, "9000",
                                PS_SERVER_HOST, "0.0.0.0",
                                LE_SERVER_PORT, "9001",
                                LE_SERVER_HOST, "0.0.0.0",
                                ZOO_SERVER, "zoo1:2888:3888;2181"
                        )
                )
                .addNetwork(dockerNet);

        proxy2 = new DockerService(p2)
                .setHost(p2)
                .setContainerName(p2)
                .setBuildContext(buildContext)
                .addPorts(List.of("9010:9010", "9011:9011"))
                .addEnvironmentVariables(
                        Map.of(
                            PS_SERVER_PORT, "9010",
                            PS_SERVER_HOST, "0.0.0.0",
                            LE_SERVER_PORT, "9011",
                            LE_SERVER_HOST, "0.0.0.0",
                            ZOO_SERVER, "zoo2:2888:3888;2181"
                        )
                )
                .addNetwork(dockerNet);

        proxy3 = new DockerService(p3)
                .setHost(p3)
                .setContainerName(p3)
                .setBuildContext(buildContext)
                .addPorts(List.of("9020:9020","9021:9021"))
                .addEnvironmentVariables(
                        Map.of(
                            PS_SERVER_PORT, "9020",
                            PS_SERVER_HOST, "0.0.0.0",
                            LE_SERVER_PORT, "9021",
                            LE_SERVER_HOST, "0.0.0.0",
                            ZOO_SERVER, "zoo3:2888:3888;2181"
                        )
                )
                .addNetwork(dockerNet);

        zoo1 = new DockerService(z1)
                .setImage(zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z1)
                .setContainerName(z1)
                .addPorts(List.of("2181:2181", "2888:2888", "3888:3888"))
                .addEnvironmentVariables(Map.of(ZOO_MY_ID, "1", ZOO_SERVERS, zooServers))
                .addDependencies(List.of(p1,p2,p3))
                .addNetwork(dockerNet);


        zoo2 = new DockerService(z2)
                .setImage(zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z2)
                .setContainerName(z2)
                .addPorts(List.of("2182:2181", "2889:2888", "3889:3888"))
                .addEnvironmentVariables(Map.of(ZOO_MY_ID, "2", ZOO_SERVERS, zooServers))
                .addDependencies(List.of(p1,p2,p3))
                .addNetwork(dockerNet);


        zoo3 = new DockerService(z3)
                .setImage(zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z3)
                .setContainerName(z3)
                .addPorts(List.of("2183:2181", "2840:2888", "3840:3888"))
                .addEnvironmentVariables(Map.of(ZOO_MY_ID, "3", ZOO_SERVERS, zooServers))
                .addDependencies(List.of(p1,p2,p3))
                .addNetwork(dockerNet);



        new DockerComposeGenerator()
                .setVersion(version)
                .addServices(List.of(proxy1, proxy2, proxy3, zoo1, zoo2, zoo3))
                .addNetwork(dockerNet)
                .generate();
    }
}
