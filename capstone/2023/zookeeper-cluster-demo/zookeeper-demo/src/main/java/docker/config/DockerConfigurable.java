package docker.config;

import docker.components.DockerNetwork;
import docker.components.DockerService;
import docker.utils.CodeGenerator;

import java.util.*;

/**
 * This class is used to set docker configuration and generate a docker-compose.yml file
 */

public class DockerConfigurable {


    private static final String DOCKER_COMPOSE_FILE_NAME = "docker-compose.yml";

    private static CodeGenerator codeGenerator = new CodeGenerator();
    private static String version;
    private static Map<String, DockerService> dockerServices = new LinkedHashMap<>();
    private static List<DockerNetwork> dockerNetworks = new ArrayList<DockerNetwork>();

    /**
     * Configurations:
     * # of containers
     *
     */

    public DockerConfigurable setVersion(String version) {
        DockerConfigurable.version = version;
        return this;
    }

    /**
     *
     *
     * Programmatically generate docker file from user input configuration.
     *
     * Invokable through j-unit
     *
     * Config object: ips, ports, num instances, tick time
     *
     */
    public DockerConfigurable addService(String serviceName, DockerService dockerService) {
        dockerServices.put(serviceName, dockerService);
        return this;
    }

    public DockerConfigurable addNetwork(DockerNetwork dockerNetwork) {
        dockerNetworks.add(dockerNetwork);
        return this;
    }

    public void generateDockerCompose() {
        codeGenerator.emitLine("version: " + version);
        codeGenerator.emitLine();

        if (!dockerServices.isEmpty()) {
            codeGenerator.emitLine("services:");
            codeGenerator.indent();
            for (Map.Entry<String,DockerService> entry : dockerServices.entrySet()) {
                codeGenerator.emitLine();
                codeGenerator.emitStart(entry.getKey() + ":");
                codeGenerator.indent();

                DockerService service = entry.getValue();

                if (service.getHost() != null) {
                    codeGenerator.emitLine("hostname: " + service.getHost());
                }

                codeGenerator.emitLine("container_name: " + service.getContainerName());

                if (service.getImage() != null) {
                    codeGenerator.emitLine("image: " + service.getImage());
                } else if (!service.getBuildContext().isEmpty()) {
                    codeGenerator.emitLine("build:");
                    codeGenerator.indent();
                    service.getBuildContext().entrySet().forEach(e -> {
                        if (e.getValue() instanceof String) {
                            codeGenerator.emitLine(e.getKey() + ": " + e.getValue());
                        } else if (e.getValue() instanceof Map<?,?>) {
                            codeGenerator.emitLine(e.getKey() + ":");
                            Map<?,?> m = (Map<?, ?>) e.getValue();
                            codeGenerator.indent();
                            m.entrySet().forEach(e1 -> {codeGenerator.emitLine(e1.getKey() + ": " + e1.getValue());});
                            codeGenerator.dedent();
                        } else if (e.getValue() instanceof List<?>) {
                            codeGenerator.emitLine(e.getKey() + ":");
                            List<?> l = (List<?>) e.getValue();
                            codeGenerator.indent();
                            l.forEach(e1 -> {codeGenerator.emitLine("- " + e1.toString());});
                            codeGenerator.dedent();
                        }
                    });
                    codeGenerator.dedent();
                }

                if (!service.getPorts().isEmpty()) {
                    codeGenerator.emitLine("ports:");
                    codeGenerator.indent();
                    service.getPorts().forEach(port -> codeGenerator.emitLine("- " + port));
                    codeGenerator.dedent();
                }

                if (service.getRestartPolicy() != null) {
                    codeGenerator.emitLine("restart: " + service.getRestartPolicy());
                }

                if (!service.getEnvironment().isEmpty()) {
                    codeGenerator.emitLine("environment:");
                    codeGenerator.indent();
                    service.getEnvironment().entrySet().stream().forEach(e -> {
                        codeGenerator.emitLine(e.getKey() + ": " + e.getValue());
                    });
                    codeGenerator.dedent();
                }

                if (!service.getDependsOn().isEmpty()) {
                    codeGenerator.emitLine("depends_on:");
                    codeGenerator.indent();

                    service.getDependsOn().stream().forEach(dependency -> {
                        codeGenerator.emitLine("- " + dependency);
                    });
                    codeGenerator.dedent();
                }

                if (!service.getNetworks().isEmpty()) {
                    codeGenerator.emitLine("networks:");
                    codeGenerator.indent();
                    service.getNetworks().forEach(network -> {codeGenerator.emitLine("- " + network.getName());});
                    codeGenerator.dedent();
                }


                codeGenerator.dedent();
            }
            codeGenerator.dedent();
        }

        if (!dockerNetworks.isEmpty()) {
            codeGenerator.emitLine();
            codeGenerator.emitLine("networks:");
            codeGenerator.indent();
            dockerNetworks.forEach(network -> {
                codeGenerator.emitLine(network.getName() + ":");
                codeGenerator.indent();
                if (network.getDriver() != null) {
                    codeGenerator.emitLine("driver: " + network.getDriver());
                }
                codeGenerator.dedent();
            });
            codeGenerator.dedent();
        }
    }


    public static void main(String[] args) {
        String version = "'3.1'";

        String p1 = "proxy1";
        String p2 = "proxy2";
        String p3 = "proxy3";

        String z1 = "zoo1";
        String z2 = "zoo2";
        String z3 = "zoo3";

        Map<String, Object> buildContext = new HashMap<>();
        buildContext.put("context", "./demo-pull-build-startcontainer");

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

        proxy1 = new DockerService(p1,buildContext)
                .setHost(p1)
                .addPort("9000:9000")
                .addPort("9001:9001")
                .addEnvironmentVariable(PS_SERVER_PORT, "'9000'")
                .addEnvironmentVariable(PS_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(LE_SERVER_PORT, "'9001'")
                .addEnvironmentVariable(LE_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(ZOO_SERVER, "zoo1:2888:3888;2181")
                .addNetwork(dockerNet);

        proxy2 = new DockerService(p2,buildContext)
                .setHost(p2)
                .addPort("9010:9010")
                .addPort("9011:9011")
                .addEnvironmentVariable(PS_SERVER_PORT, "'9010'")
                .addEnvironmentVariable(PS_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(LE_SERVER_PORT, "'9011'")
                .addEnvironmentVariable(LE_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(ZOO_SERVER, "zoo2:2888:3888;2181")
                .addNetwork(dockerNet);

        proxy3 = new DockerService(p3,buildContext)
                .setHost(p3)
                .addPort("9020:9020")
                .addPort("9021:9021")
                .addEnvironmentVariable(PS_SERVER_PORT, "'9020'")
                .addEnvironmentVariable(PS_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(LE_SERVER_PORT, "'9021'")
                .addEnvironmentVariable(LE_SERVER_HOST, "'0.0.0.0'")
                .addEnvironmentVariable(ZOO_SERVER, "zoo3:2888:3888;2181")
                .addNetwork(dockerNet);

        zoo1 = new DockerService(z1, zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z1)
                .addPort("2181:2181")
                .addPort("2888:2888")
                .addPort("3888:3888")
                .addEnvironmentVariable(ZOO_MY_ID, "1")
                .addEnvironmentVariable(ZOO_SERVERS, zooServers)
                .addDependency(p1)
                .addDependency(p2)
                .addDependency(p3)
                .addNetwork(dockerNet);


        zoo2 = new DockerService(z2, zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z2)
                .addPort("2182:2181")
                .addPort("2889:2888")
                .addPort("3889:3888")
                .addEnvironmentVariable(ZOO_MY_ID, "2")
                .addEnvironmentVariable(ZOO_SERVERS, zooServers)
                .addDependency(p1)
                .addDependency(p2)
                .addDependency(p3)
                .addNetwork(dockerNet);


        zoo3 = new DockerService(z3, zookeeperImage)
                .setRestartPolicy("always")
                .setHost(z3)
                .addPort("2183:2181")
                .addPort("2840:2888")
                .addPort("3840:3888")
                .addEnvironmentVariable(ZOO_MY_ID, "3")
                .addEnvironmentVariable(ZOO_SERVERS, zooServers)
                .addDependency(p1)
                .addDependency(p2)
                .addDependency(p3)
                .addNetwork(dockerNet);



        DockerConfigurable dockerConfigurable = new DockerConfigurable()
                .setVersion(version)
                .addService(p1, proxy1)
                .addService(p2, proxy2)
                .addService(p3, proxy3)
                .addService(z1, zoo1)
                .addService(z2, zoo2)
                .addService(z3, zoo3)
                .addNetwork(dockerNet);


        dockerConfigurable.generateDockerCompose();
    }
}
