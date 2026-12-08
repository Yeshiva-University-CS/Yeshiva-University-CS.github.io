package composegenerator;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.yaml.snakeyaml.DumperOptions;
import org.yaml.snakeyaml.Yaml;

import composegenerator.components.DockerNetwork;
import composegenerator.components.DockerService;

import java.io.IOException;
import java.io.PrintStream;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class DockerComposeGenerator {

    private final Logger logger = LogManager.getLogger(DockerComposeGenerator.class);
    private final Map<String, Object> dockerCompose = new LinkedHashMap<>();

    public DockerComposeGenerator setVersion(String version) {
        dockerCompose.putIfAbsent("version", version);
        return this;
    }

    public DockerComposeGenerator addService(DockerService service) {
        final String key = "services";
        if (!dockerCompose.containsKey(key)) {
            dockerCompose.put(key, new LinkedHashMap<String, Object>());
        }
        @SuppressWarnings("unchecked")
        Map<String, Object> map = (Map<String, Object>) dockerCompose.get(key);
        map.put(service.getServiceName(), service.getService());
        return this;
    }

    public DockerComposeGenerator addServices(List<DockerService> services) {
        services.forEach(this::addService);
        return this;
    }

    public DockerComposeGenerator addNetwork(DockerNetwork network) {
        final String key = "networks";
        if (!dockerCompose.containsKey(key)) {
            dockerCompose.put(key, new LinkedHashMap<>());
        }
        @SuppressWarnings("unchecked")
        Map<String, Object> map = (Map<String, Object>) dockerCompose.get(key);
        map.putIfAbsent(network.getName(), network.getNetwork());
        return this;
    }

    public DockerComposeGenerator addNetworks(List<DockerNetwork> networks) {
        networks.forEach(this::addNetwork);
        return this;
    }

    public void generate() {
        DumperOptions options = new DumperOptions();
        options.setDefaultFlowStyle(DumperOptions.FlowStyle.BLOCK);
        options.setPrettyFlow(true);
        options.setIndent(2);
        options.setIndicatorIndent(2);
        options.setIndentWithIndicator(true);

        Yaml yaml = new Yaml(options);

        String yamlString = yaml.dump(this.dockerCompose);

        // Write YAML to file
        try {
            PrintStream writer = new PrintStream("../dt-artifacts/docker-compose.yml");
            writer.write(yamlString.getBytes());
            writer.close();
            logger.info("Docker Compose file generated successfully.");
        } catch (IOException e) {
            logger.error("Error while generating Docker Compose file");
            logger.throwing(e);
        }
    }
}
