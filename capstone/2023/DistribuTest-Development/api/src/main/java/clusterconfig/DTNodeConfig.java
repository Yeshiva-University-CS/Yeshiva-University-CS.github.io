package clusterconfig;

import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;

public class DTNodeConfig {

    private final String nodeName;

    private final Set<Port> ports;

    private final Map<String, String> envVars;

    private final List<String> args;

    /**
     * Basic DistribuTest Node Configuration Object Constructor
     * 
     * @param nodeName
     */

    public DTNodeConfig(String nodeName) {
        this(nodeName, new HashSet<>());
    }

    /**
     * Basic DistribuTest Node Configuration Object Constructor
     * 
     * Ports on this specific node will be opened for the test
     * 
     * @param nodeName
     * @param ports
     */
    public DTNodeConfig(String nodeName, Set<Port> ports) {
        this(nodeName, ports, new HashMap<>(), new ArrayList<>());
    }

    /**
     * Basic DistribuTest Node Configuration Object Constructor
     * 
     * Ports on this specific node will be opened for the test
     * Args will be used to start your application on this node
     * 
     * @param nodeName
     * @param ports
     * @param envVars
     */

    public DTNodeConfig(String nodeName, Set<Port> ports, List<String> args) {
        this(nodeName, ports, new HashMap<>(), args);
    }

    /**
     * Basic DistribuTest Node Configuration Object Constructor
     * 
     * Ports on this specific node will be opened for the test
     * Args will be used to start your application on this node
     * EnvVars will be set in this node's execution environment
     * 
     * @param nodeName
     * @param ports
     * @param envVars
     * @param args
     */

    public DTNodeConfig(String nodeName, Set<Port> ports, Map<String, String> envVars, List<String> args) {
        validateNodeName(nodeName);
        this.nodeName = nodeName;
        this.ports = new HashSet<>();
        this.ports.addAll(ports);
        this.envVars = new HashMap<>();
        this.envVars.putAll(envVars);
        this.args = new ArrayList<>();
        this.args.addAll(args);
    }

    /**
     * Returns the name of the node
     * 
     * @return
     */
    public String getName() {
        return nodeName;
    }

    /**
     * Returns an unmodifiable set of ports open for this node
     * 
     * @return
     */

    public Set<Port> getPorts() {
        return Collections.unmodifiableSet(ports);
    }

    /**
     * Adds the given ports to this node
     * 
     * @param ports
     */
    public void addPorts(Set<Port> ports) {
        this.ports.addAll(ports);
    }

    /**
     * Returns an unmodifiable map of environment variables set for this node
     * 
     * @return
     */
    public Map<String, String> getEnvVars() {
        return Collections.unmodifiableMap(envVars);
    }

    /**
     * Adds the given environment variables to this node
     * 
     * @param envVars
     */

    public void addEnvVars(Map<String, String> envVars) {
        this.envVars.putAll(envVars);
    }

    /**
     * Returns an unmodifiable list of the arguments used to start your application
     * on this node
     * 
     * @return
     */

    public List<String> getArgs() {
        return Collections.unmodifiableList(args);
    }

    /**
     * Adds the given arguments to this node
     * 
     * @param args
     */

    public void addArgs(List<String> args) {
        this.args.addAll(args);
    }

    @Override
    public int hashCode() {
        return Objects.hash(nodeName, ports, envVars, args);
    }

    @Override
    public boolean equals(Object arg0) {
        if (this == arg0) {
            return true;
        }
        if (arg0 == null) {
            return false;
        }
        if (getClass() != arg0.getClass()) {
            return false;
        }
        DTNodeConfig other = (DTNodeConfig) arg0;
        return Objects.equals(nodeName, other.nodeName) && Objects.equals(ports, other.ports)
                && Objects.equals(envVars, other.envVars) && Objects.equals(args, other.args);
    }

    @Override
    public String toString() {
        return "DTNodeConfig [nodeName=" + nodeName + ", ports=" + ports + ", envVars=" + envVars + ", args=" + args
                + "]";
    }

    /**
     * Validates that the given node name is valid (Docker DNS compliant)
     * 
     * @param nodeName
     */
    private void validateNodeName(String nodeName) {
        if (nodeName == null || nodeName.length() < 1) {
            throw new IllegalArgumentException("Node names must not be null or empty");
        }
        if (!nodeName.matches(nodeNameRegex)) {
            throw new IllegalArgumentException("Node name is invalid name was: " + nodeName);
        }
    }

    /*
     * Retrieved from
     * https://stackoverflow.com/questions/39671641/regex-to-parse-docker-tag
     * 
     * This may not be correct, but is close enough for now
     * 
     *
     */

    private final String nodeNameRegex = "^(?:(?=[^:\\/]{1,253})(?!-)[a-zA-Z0-9-]{1,63}(?<!-)(?:\\.(?!-)[a-zA-Z0-9-]{1,63}(?<!-))*(?::[0-9]{1,5})?/)?((?![._-])(?:[a-z0-9._-]*)(?<![._-])(?:/(?![._-])[a-z0-9._-]*(?<![._-]))*)(?::(?![.-])[a-zA-Z0-9_.-]{1,128})?$";
}
