package composegenerator.components;

import java.util.LinkedHashMap;
import java.util.Map;

public class DockerNetwork {

    private final Map<String, Object> dockerNetwork;
    private final String name;

    public DockerNetwork(String name) {
        this.name = name;
        this.dockerNetwork = new LinkedHashMap<>();
    }

    public DockerNetwork setDriver(String driver) {
        dockerNetwork.putIfAbsent("driver", driver);
        return this;
    }

    public DockerNetwork addExtraField(String key, Object value) {
        dockerNetwork.putIfAbsent(key, value);
        return this;
    }

    public DockerNetwork addExtraFields(Map<String, Object> fields) {
        fields.entrySet().forEach(entry -> addExtraField(entry.getKey(), entry.getValue()));
        return this;
    }



    public String getName() {
        return this.name;
    }

    public Map<String, Object> getNetwork() {
        return this.dockerNetwork;
    }

}
