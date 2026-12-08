package docker;

import docker.components.DockerNetwork;
import docker.components.DockerService;
import org.yaml.snakeyaml.DumperOptions;
import org.yaml.snakeyaml.Yaml;

import java.io.IOException;
import java.io.PrintStream;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class DockerComposeGenerator {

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
            PrintStream writer = new PrintStream("docker-compose.yml");
            writer.write(yamlString.getBytes());
            writer.close();
            System.out.println("Docker Compose file generated.");
        } catch (IOException e) {
            System.err.println("Error writing Docker Compose file.");
        }
    }
}
