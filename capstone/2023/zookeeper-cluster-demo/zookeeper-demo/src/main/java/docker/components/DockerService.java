package docker.components;

import docker.utils.CodeGenerator;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;


public class DockerService {
    private final String containerName;
    private String image;
    private final Map<String, Object> buildContext = new HashMap<>();
    private String restartPolicy;
    private String host;
    private final List<String> ports = new ArrayList<>();
    private final Map<String, String> environment = new HashMap<>();
    private final Map<String, String> volumes = new HashMap<>();
    private final List<String> externalVolumes = new ArrayList<>();
    private final List<String> dependsOn = new ArrayList<>();
    private final Map<String, Object> extra = new HashMap<>();
    private final List<DockerNetwork> networks = new ArrayList<>();

    public DockerService(String containerName, String image) {
        this.containerName = containerName;
        this.image = image;
    }

    public DockerService(String containerName, Map<String, Object> buildContext) {
        this.containerName = containerName;
        this.buildContext.putAll(buildContext);
    }

    public DockerService setHost(String host) {
        this.host = host;
        return this;
    }

    public DockerService setRestartPolicy(String restartPolicy) {
        this.restartPolicy = restartPolicy;
        return this;
    }

    public DockerService addPort(String port) {
        ports.add(port);
        return this;
    }

    public DockerService addEnvironmentVariable(String key, String value) {
        environment.put(key, value);
        return this;
    }

    public DockerService addNamedVolume(String volume) {
        volumes.put(volume, null);
        return this;
    }

    public DockerService addNamedVolume(String source, String target) {
        volumes.put(source, target);
        return this;
    }

    public DockerService addInternalVolume(String volume) {
        externalVolumes.add(volume);
        return this;
    }


    public DockerService addDependency(String service) {
        dependsOn.add(service);
        return this;
    }

    public DockerService addExtraField(String key, Object value) {
        extra.put(key, value);
        return this;
    }

    public DockerService addNetwork(DockerNetwork network) {
        networks.add(network);
        return this;
    }

    public String getContainerName() {
        return containerName;
    }

    public String getImage() {
        return image;
    }

    public String getHost() {
        return host;
    }

    public String getRestartPolicy() {
        return restartPolicy;
    }

    public List<String> getPorts() {
        return ports;
    }

    public Map<String, String> getEnvironment() {
        return environment;
    }

    public Map<String, String> getVolumes() {
        return volumes;
    }

    public List<String> getDependsOn() {
        return dependsOn;
    }

    public Map<String, Object> getExtra() {
        return extra;
    }

    public List<DockerNetwork> getNetworks() {
        return networks;
    }

    public void setImage(String image) {
        this.image = image;
    }

    public Map<String, Object> getBuildContext() {
        return buildContext;
    }

    public List<String> getExternalVolumes() {
        return externalVolumes;
    }
}
