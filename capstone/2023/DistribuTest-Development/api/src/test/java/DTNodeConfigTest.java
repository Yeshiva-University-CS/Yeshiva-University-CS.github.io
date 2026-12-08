import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.junit.Test;

import clusterconfig.DTNodeConfig;
import clusterconfig.Port;
import clusterconfig.Port.Protocol;

/**
 * DTNodeConfigTest
 */
public class DTNodeConfigTest {
    @Test
    public void testNameConstructor() {
        DTNodeConfig node = new DTNodeConfig("node");
        assertEquals("node", node.getName());
        assertTrue(node.getPorts().isEmpty());
        assertTrue(node.getArgs().isEmpty());
        assertTrue(node.getEnvVars().isEmpty());

        node.addArgs(List.of("arg1", "arg2"));
        assertEquals(List.of("arg1", "arg2"), node.getArgs());

        node.addEnvVars(Map.of("env1", "val1", "env2", "val2"));
        assertEquals(Map.of("env1", "val1", "env2", "val2"), node.getEnvVars());

        node.addPorts(Set.of(new Port(8080, Protocol.TCP), new Port(8081, Protocol.TCP)));
        assertEquals(Set.of(new Port(8080, Protocol.TCP), new Port(8081, Protocol.TCP)), node.getPorts());
    }

    @Test
    public void testNamePortsConstructor() {
        DTNodeConfig node = new DTNodeConfig("node", Collections.emptySet());
        assertEquals("node", node.getName());
        assertTrue(node.getPorts().isEmpty());
        assertTrue(node.getArgs().isEmpty());
        assertTrue(node.getEnvVars().isEmpty());

        node.addPorts(Set.of(new Port(1, Protocol.TCP), new Port(2, Protocol.TCP), new Port(3, Protocol.TCP)));
        assertEquals(Set.of(new Port(1, Protocol.TCP), new Port(2, Protocol.TCP), new Port(3, Protocol.TCP)),
                node.getPorts());
    }

}