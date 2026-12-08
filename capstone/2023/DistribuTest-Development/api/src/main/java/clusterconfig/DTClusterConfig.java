package clusterconfig;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;

public class DTClusterConfig {

    private final Set<DTNodeConfig> nodeConfigs;

    /**
     * Basic DistribuTest Configuration Object Constructor
     * 
     * @param nodeConfigs cannot be null or empty
     */

    public DTClusterConfig(Set<DTNodeConfig> nodeConfigs) {
        if (nodeConfigs == null || nodeConfigs.isEmpty())
            throw new IllegalArgumentException("Node configs must not be null or empty");
        this.nodeConfigs = nodeConfigs;
    }

    /**
     * Returns an unmodifiable set of node configs
     * 
     * @return
     */

    public Set<DTNodeConfig> getNodeConfigs() {
        return Collections.unmodifiableSet(nodeConfigs);
    }

    /**
     * Adds the given ports to all node configs
     * 
     * @param ports
     */
    public void addPortsToAll(Set<Port> ports) {
        for (DTNodeConfig nodeConfig : nodeConfigs) {
            nodeConfig.addPorts(ports);
        }
    }

    /**
     * Adds the given environment variables to all node configs
     * 
     * @param envVars
     */
    public void addEnvVarsToAll(Map<String, String> envVars) {
        for (DTNodeConfig nodeConfig : nodeConfigs) {
            nodeConfig.addEnvVars(envVars);
        }
    }

    /**
     * Adds the given arguments to all node configs
     * 
     * @param args
     */
    public void addArgsToAll(List<String> args) {
        for (DTNodeConfig nodeConfig : nodeConfigs) {
            nodeConfig.addArgs(args);
        }
    }

    @Override
    public boolean equals(Object arg0) {
        if (arg0 == null)
            return false;
        if (arg0 == this)
            return true;
        if (!(arg0 instanceof DTClusterConfig))
            return false;
        DTClusterConfig other = (DTClusterConfig) arg0;
        return nodeConfigs.equals(other.nodeConfigs);
    }

    @Override
    public int hashCode() {
        return nodeConfigs.hashCode();
    }

    @Override
    public String toString() {
        return "DTConfig [nodeConfigs=" + nodeConfigs + "]";
    }

}
