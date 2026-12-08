package clustermanagement;

import java.io.File;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.URISyntaxException;
import java.net.URL;
import java.nio.file.Paths;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.TimeUnit;

import message.address.Address;
import message.impl.InetAddressImpl;
import org.apache.logging.log4j.Level;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.logging.log4j.io.IoBuilder;

import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.api.command.BuildImageCmd;
import com.github.dockerjava.core.DefaultDockerClientConfig;
import com.github.dockerjava.core.DockerClientConfig;
import com.github.dockerjava.core.DockerClientImpl;
import com.github.dockerjava.api.command.BuildImageResultCallback;
import com.github.dockerjava.api.command.PullImageResultCallback;
import com.github.dockerjava.httpclient5.ApacheDockerHttpClient;
import com.github.dockerjava.transport.DockerHttpClient;

import clusterconfig.DTClusterConfig;
import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import composegenerator.DockerComposeGenerator;
import composegenerator.components.DockerNetwork;
import composegenerator.components.DockerService;

public class ClusterManager {

    final public Logger logger = LogManager.getLogger(ClusterManager.class);

    final public static String NODE_DOCKERFILE_NAME = "dockerfile"; // stored in resources
    final public static String NODE_IMAGE_TAG = "nodeimage"; // tag of the image that will be built from the dockerfile
    final public static String DOCKER_STACK_NAME = "dt-cluster"; // name of the docker stack - not particularly
                                                                 // important
    final public static String DOCKER_NETWORK = "dt-network";
    final public static String DOCKER_NETWORK_DRIVER = "bridge";

    // TODO confirm that these are the ports for the proxies
    final public static String PROXY_TCP_PORT = "9000";
    final public static String PROXY_UDP_PORT = "9001";

    final private Set<Integer> exposedPorts;
    final private Map<DTNodeConfig, Node> nodeMap;
    private GatewayNode gatewayNode;

    public ClusterManager() {
        this.nodeMap = new HashMap<>();
        this.exposedPorts = new HashSet<>();
    }

    private void generateDockerCompose(DTClusterConfig clusterConfig, String baseImageId) {

        DockerNetwork network = new DockerNetwork(DOCKER_NETWORK)
                .setDriver(DOCKER_NETWORK_DRIVER);

        List<DockerService> services = new ArrayList<>();

        services.add(createZookeeperService(network));
        services.add(createKafkaService(clusterConfig, network));

        if(this.gatewayNode != null) {
            services.add(createGatewayService(network, baseImageId));
        }

        for (DTNodeConfig nodeConfig : clusterConfig.getNodeConfigs()) {
            String nodeName = nodeConfig.getName();
            String proxyName = nodeName + "-proxy";

            // Create clustermanagement.Node Service Object
            DockerService service = new DockerService(nodeName);
            service.setContainerName(nodeName);
            service.setImage(baseImageId);

            for (Port port : nodeConfig.getPorts()) {
                if (port.hasExposedPort()){
                    if (!exposedPorts.add(port.getExposedPort())){
                        throw new IllegalArgumentException("Port " + port.getExposedPort() + " is already exposed");
                    }
                    service.addPort(port.getExposedPort() + ":" + port.getPortNumber());
                }
                else {
                    service.addPort(String.valueOf(port.getPortNumber()));
                }
            }

            nodeConfig.getEnvVars().forEach(service::addEnvironmentVariable);
            service.addEnvironmentVariable("PORTS", generatePortsAndProtocolsString(nodeConfig));
            service.addEnvironmentVariable("PROXY", proxyName);
            service.addField("volumes", List.of("../dt-artifacts:/dt-artifacts"));
            service.addField("command",
                    nodeConfig.getArgs().size() == 1 ? nodeConfig.getArgs().get(0) : nodeConfig.getArgs());
            // nodeConfig.getArgs().size()=1

            service.addField("cap_add", List.of("ALL"));

            service.addNetwork(network);
            service.addDependency(proxyName);
            services.add(service);

            // Create Proxy Service Object
            DockerService proxyService = new DockerService(proxyName);
            proxyService.setContainerName(nodeConfig.getName() + "-proxy");
            proxyService.setImage(baseImageId);
            proxyService.addPort(PROXY_TCP_PORT);
            proxyService.addPort(PROXY_UDP_PORT);
            proxyService.addEnvironmentVariable("NODE", nodeName);
            proxyService.addField("volumes", List.of("../dt-artifacts:/dt-artifacts"));
            proxyService.addField("command", List.of("java", "-jar", "/dt-artifacts/Proxy.jar", "Main"));
            proxyService.addNetwork(network);
            proxyService.addField("depends_on", Map.of("kafka", Map.of("condition", "service_healthy")));
            services.add(proxyService);

            Address proxyAddress = new InetAddressImpl()
                    .setHost(proxyName)
                    .setPort(9000);
            // TODO decide on topic names
            String kafkaTopic = proxyName + "-topic";
            this.nodeMap.put(nodeConfig, new Node(kafkaTopic, proxyAddress, nodeConfig));
        }

        new DockerComposeGenerator()
                .setVersion("3.1")
                .addServices(services)
                .addNetwork(network)
                .generate();
    }

    public Map<DTNodeConfig, Node> getNodes(){
        return this.nodeMap;
    }

    private String generatePortsAndProtocolsString(DTNodeConfig nodeConfig) {
        StringBuilder sb = new StringBuilder();
        for (Port port : nodeConfig.getPorts()) {
            sb.append(port.getPortNumber() + "/" + port.getProtocol() + ";");
        }
        return sb.toString();
    }

    public void configureGatewayService(int port, int intervalSeconds, int maxRetries){
        this.gatewayNode = new GatewayNode(port, intervalSeconds, maxRetries);
    }

    private DockerService createGatewayService(DockerNetwork network, String baseImageId) {
        DockerService dtGateway = new DockerService("dt-gateway");
        dtGateway.setContainerName("dt-gateway");
        dtGateway.setImage(baseImageId);
        dtGateway.addPort(gatewayNode.getPort() + ":" + gatewayNode.getPort());
        dtGateway.addEnvironmentVariable("DT_GATEWAY_PORT", gatewayNode.getPort());
        dtGateway.addEnvironmentVariable("DT_GATEWAY_RETRY_TIMEOUT_SECONDS", gatewayNode.getIntervalSeconds());
        dtGateway.addEnvironmentVariable("DT_GATEWAY_MAX_RETRIES", gatewayNode.getMaxRetries());
        dtGateway.addField("volumes", List.of("../dt-artifacts:/dt-artifacts"));
        dtGateway.addField("command", List.of("java", "-jar", "/dt-artifacts/Gateway.jar", "Main"));
        dtGateway.addNetwork(network);
        return dtGateway;
    }

    private DockerService createZookeeperService(DockerNetwork network) {
        DockerService zookeeperService = new DockerService("zookeeper");
        zookeeperService.setContainerName("zookeeper");
        zookeeperService.setImage("wurstmeister/zookeeper");// I may have to make a buildZookeeperBaseImage()
        zookeeperService.addPort("2181:2181");// 2181:2181?
        // service.addPort(2181);
        zookeeperService.addNetwork(network);// Is this neccesary?
        return zookeeperService;
    }

    private DockerService createKafkaService(DTClusterConfig clusterConfig, DockerNetwork network) {
        List<String> topicConfigs = new ArrayList<>(clusterConfig.getNodeConfigs().stream()
                .map(config -> config.getName() + ":1:1")
                .toList());

        topicConfigs.add("GLOBAL");

        StringBuilder sb = new StringBuilder(topicConfigs.get(0));
        for (int i = 1; i < topicConfigs.size(); i++) {
            sb.append("," + topicConfigs.get(i));
        }

        Map<String, String> kafkaEnvVars = Map.of(
                // "KAFKA_ADVERTISED_HOST_NAME", "localhost",
                "KAFKA_LISTENER_SECURITY_PROTOCOL_MAP", "PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT",
                "KAFKA_ADVERTISED_LISTENERS", "PLAINTEXT://kafka:29094,PLAINTEXT_HOST://localhost:9093",
                "KAFKA_LISTENERS", "PLAINTEXT://0.0.0.0:29094,PLAINTEXT_HOST://0.0.0.0:9092",
                "KAFKA_ZOOKEEPER_CONNECT", "zookeeper:2181",
                "KAFKA_CREATE_TOPICS", sb.toString());

        DockerService kafkaService = new DockerService("kafka");
        kafkaService.setContainerName("kafka");
        kafkaService.setImage("wurstmeister/kafka");// I may have to make a buildKafkaBaseImage()
        kafkaService.addPort("9093:9092");// 9092:9092?
        // service.addPort(9092);
        kafkaEnvVars.forEach(kafkaService::addEnvironmentVariable);
        kafkaService.addNetwork(network);// Is this neccesary?
        kafkaService.addDependency("zookeeper");
        String testHealth = "kafka-topics.sh --bootstrap-server 127.0.0.1:29094 --topic node1 --describe";
        kafkaService.addField("healthcheck", Map.of(
                "test", testHealth,
                "interval", "2s",
                "timeout", "5s",
                "retries", 30));
        return kafkaService;
    }

    public boolean terminateCluster() {
        logger.info("Terminating cluster");
        Process dockerCompose = null;
        try {
            // add arguments to docker-compose command here
            dockerCompose = Runtime.getRuntime().exec("docker-compose -p " + DOCKER_STACK_NAME + " down");
        } catch (IOException e) {
            logger.error("Failed to terminate cluster " + DOCKER_STACK_NAME + " with docker-compose");
            logger.throwing(e);
        }

        assert dockerCompose != null;

        try {
            OutputStream out = IoBuilder.forLogger(logger).setLevel(Level.INFO).buildPrintStream();
            OutputStream err = IoBuilder.forLogger(logger).setLevel(Level.INFO).buildPrintStream();

            dockerCompose.getInputStream().transferTo(out);
            dockerCompose.getErrorStream().transferTo(err);
        } catch (IOException e) {
            logger.warn("Failed to transfer docker-compose output to logger");
            logger.throwing(Level.WARN, e);
        }

        try {
            // waits for the docker-compose process to exit
            logger.info("Waiting for cluster to terminate and docker-compose to exit");
            dockerCompose.waitFor();
        } catch (InterruptedException e) {
            logger.error("Interrupted while waiting for docker-compose to exit");
            logger.throwing(e);
        }

        // returns false if the cluster initialization failed
        if (dockerCompose.exitValue() != 0) {
            logger.error("Failed to terminate cluster " + DOCKER_STACK_NAME + " with docker-compose - exit code: "
                    + dockerCompose.exitValue());
            return false;
        }
        logger.info("Cluster terminated successfully");
        return true;
    }

    public boolean initializeCluster(DTClusterConfig clusterConfig) {
        // todo - augment clusterconfig with proxies and kafka
        terminateCluster();
        logger.info("Initializing cluster");
        String imageId = buildBaseImage();

        logger.info("Base image with id: " + imageId);
        logger.info("Generating docker-compose file");
        generateDockerCompose(clusterConfig, imageId);

        Process dockerCompose = null;
        try {
            // add arguments to docker-compose command here
            dockerCompose = Runtime.getRuntime()
                    .exec("docker-compose -p " + DOCKER_STACK_NAME + " -f ../dt-artifacts/docker-compose.yml up -d");
        } catch (IOException e) {
            logger.error("Failed to initialize cluster " + DOCKER_STACK_NAME + " with docker-compose");
            logger.throwing(e);
        }

        assert dockerCompose != null;

        try {
            // transfers streams to logger
            OutputStream out = IoBuilder.forLogger(logger).setLevel(Level.INFO).buildPrintStream();
            OutputStream err = IoBuilder.forLogger(logger).setLevel(Level.INFO).buildPrintStream();
            dockerCompose.getInputStream().transferTo(out);
            dockerCompose.getErrorStream().transferTo(err);
        } catch (IOException e) {
            logger.warn("Failed to transfer docker-compose output to logger");
            logger.throwing(Level.WARN, e);
        }

        try {
            // waits for the docker-compose process to exit
            logger.info("Waiting for cluster to initialize and docker-compose to exit");
            dockerCompose.waitFor();
        } catch (InterruptedException e) {
            logger.error("Interrupted while waiting for docker-compose to exit");
            logger.throwing(e);
        }

        // returns false if the cluster initialization failed
        if (dockerCompose.exitValue() != 0) {
            logger.error("Failed to initialize cluster " + DOCKER_STACK_NAME + " with docker-compose - exit code: "
                    + dockerCompose.exitValue());
            return false;
        }
        logger.info("Cluster initialized successfully");
        return true;
    }

    private String buildBaseImage() {

        DockerClientConfig config = DefaultDockerClientConfig.createDefaultConfigBuilder().build();
        DockerHttpClient httpClient = new ApacheDockerHttpClient.Builder()
                .dockerHost(config.getDockerHost())
                .sslConfig(config.getSSLConfig())
                .maxConnections(100)
                .connectionTimeout(Duration.ofSeconds(30))
                .responseTimeout(Duration.ofSeconds(45))
                .build();

        DockerClient dockerClient = DockerClientImpl.getInstance(config, httpClient);

        // default to attempt a pull from DockerHub
        PullImageResultCallback pullCallback = new PullImageResultCallback();
        dockerClient.pullImageCmd("sv1266/distributest:" + NODE_IMAGE_TAG).exec(pullCallback);
        try {
            // FIXME : Initial pull needed a timeout of 3 - 4 minutes for my machine.
            if (pullCallback.awaitCompletion(4, TimeUnit.MINUTES)) {
                return "sv1266/distributest:" + NODE_IMAGE_TAG;
            }
        } catch (InterruptedException e) {
            logger.error("Failed to pull image from DockerHub critical error was thrown.");
            logger.catching(e);
            System.exit(1);
        }

        logger.info(NODE_IMAGE_TAG + " image not found on DockerHub. Proceeding to build from Dockerfile");

        URL resourceUrl = this.getClass().getResource("../" + NODE_DOCKERFILE_NAME);
        File dockerfile = null;
        try {
            dockerfile = Paths.get(resourceUrl.toURI()).toFile();
        } catch (URISyntaxException e) {
            logger.error("Failed to find Dockerfile critical error was thrown. URI syntax was incorrect.");
            logger.catching(e);
            System.exit(1);
        }

        assert dockerfile != null;

        BuildImageCmd buildImageCmd = dockerClient.buildImageCmd(dockerfile);
        buildImageCmd.withTags(Set.of(NODE_IMAGE_TAG));

        BuildImageResultCallback callback = new BuildImageResultCallback();
        buildImageCmd.exec(callback);

        logger.info("Building image from Dockerfile. This may take a while...");
        return callback.awaitImageId();
    }

}