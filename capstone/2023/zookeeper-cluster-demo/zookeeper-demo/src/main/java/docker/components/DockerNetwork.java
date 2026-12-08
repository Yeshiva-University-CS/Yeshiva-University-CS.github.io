package docker.components;

import docker.utils.CodeGenerator;
import java.util.HashMap;
import java.util.Map;

public class DockerNetwork {
    private String name;
    private String driver;
    private Map<String, Object> extra = new HashMap<>();

    public DockerNetwork(String name) {
        this.name = name;
    }

    public DockerNetwork setDriver(String driver) {
        this.driver = driver;
        return this;
    }

    public DockerNetwork addExtraField(String key, Object value) {
        extra.put(key, value);
        return this;
    }

    public String getName() {
        return name;
    }

    public String getDriver() {
        return driver;
    }

    public Map<String, Object> getExtra() {
        return extra;
    }

}

