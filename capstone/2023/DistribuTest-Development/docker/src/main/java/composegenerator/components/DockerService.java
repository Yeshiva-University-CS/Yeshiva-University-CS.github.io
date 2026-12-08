package composegenerator.components;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class DockerService {
    private final Map<String, Object> dockerService;

    private final String containerName;


    public DockerService (String name) {
        this.containerName = name;
        this.dockerService = new LinkedHashMap<>();
    }

    public DockerService setContainerName(String name) {
        dockerService.putIfAbsent("container_name", name);
        return this;
    }

    public DockerService setImage(String image) {
        dockerService.putIfAbsent("image", image);
        return this;
    }

    public DockerService setBuildContext(Map<String, Object> buildContext) {
        dockerService.putIfAbsent("build", buildContext);
        return this;
    }

    public DockerService setHost(String host) {
        dockerService.putIfAbsent("hostname", host);
        return this;
    }

    public DockerService setRestartPolicy(String restartPolicy) {
        dockerService.putIfAbsent("restart", restartPolicy);
        return this;
    }

    public DockerService addPort(String port) {
        final String p = "ports";
        if (!dockerService.containsKey(p)) {
            dockerService.put(p, new ArrayList<>());
        }
        @SuppressWarnings("unchecked")
        List<String> portsList = (List<String>) dockerService.get(p);
        portsList.add(port);
        return this;
    }

    public DockerService addPorts(List<String> ports) {
        ports.forEach(port -> addPort(port));
        return this;
    }

    public DockerService addEnvironmentVariable(String key, Object value) {
        final String env = "environment";
        if (!dockerService.containsKey(env)) {
            dockerService.put(env, new LinkedHashMap<>());
        }
        @SuppressWarnings("unchecked")
        Map<String, Object> envVars = (Map<String, Object>) dockerService.get(env);
        envVars.put(key, value);
        return this;
    }

    public DockerService addEnvironmentVariables(Map<String,Object> envVars) {
        for (Map.Entry<String,Object> entry : envVars.entrySet()) {
            addEnvironmentVariable(entry.getKey(), entry.getValue());
        }
        return this;
    }

    public DockerService addDependency(String dependency) {
        final String key = "depends_on";
        if (!dockerService.containsKey(key)) {
            dockerService.put(key, new ArrayList<>());
        }
        @SuppressWarnings("unchecked")
        List<String> list = (List<String>) dockerService.get(key);
        list.add(dependency);
        return this;
    }

    public DockerService addDependencies(List<String> dependencies) {
        dependencies.forEach(dependency -> addDependency(dependency));
        return this;
    }

    public DockerService addNetwork(DockerNetwork network) {
        final String n = "networks";
        if (!dockerService.containsKey(n)) {
            dockerService.put(n, new ArrayList<>());
        }
        @SuppressWarnings("unchecked")
        List<String> networks = (List<String>) dockerService.get(n);
        networks.add(network.getName());
        return this;
    }


    public DockerService addField(String fieldName, Object value) {
        dockerService.putIfAbsent(fieldName, value);
        return this;
    }

    public String getServiceName() {
        return this.containerName;
    }
    public Map<String, Object> getService() {
        return this.dockerService;
    }
}
