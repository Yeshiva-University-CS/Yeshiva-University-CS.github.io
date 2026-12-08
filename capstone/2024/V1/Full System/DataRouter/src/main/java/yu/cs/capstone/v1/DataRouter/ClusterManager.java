package yu.cs.capstone.v1.DataRouter;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import lombok.SneakyThrows;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.zookeeper.*;
import org.springframework.stereotype.Service;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;

import java.io.IOException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

@Service
public class ClusterManager implements Watcher {

    // Zookeeper settings ########################################################
    private static final String connectString = "zookeeper"; // ZooKeeper server address
    private static final int sessionTimeout = 3000; // Session timeout in milliseconds
    private final static String parentZNode = "/storageNodes"; // Parent znode for cluster nodes
    // ###########################################################################

    private ZooKeeper zooKeeper;
    private final ServerRing serverRing;
    private final Map<String, Server> nodes = new HashMap<>();
    private final Logger logger = LogManager.getLogger();

    public ClusterManager(ServerRing serverRing) {
        this.serverRing = serverRing;
    }

    /**
     * Connects to the ZooKeeper server and starts the cluster manager.
     *
     * @throws Exception if an error occurs while starting the cluster manager.
     */
    @PostConstruct
    public void start() throws IOException, InterruptedException, KeeperException {
        logger.info("Starting cluster manager");
        this.zooKeeper = new ZooKeeper(connectString, sessionTimeout, this);

        // Check and create parent znode if it doesn't exist
        if (zooKeeper.exists(parentZNode, false) == null) {
            zooKeeper.create(parentZNode, null, ZooDefs.Ids.OPEN_ACL_UNSAFE, CreateMode.PERSISTENT);
        }

        // Register watcher for child nodes under the parent znode
        zooKeeper.getChildren(parentZNode, this);

        // Add existing nodes to the nodesSet
        checkNodes();
    }

    @SneakyThrows
    @PreDestroy
    public void stop() {
        if (zooKeeper != null) {
            // Delete the ephemeral znode to signal node shutdown
            zooKeeper.close();
        }
    }

    @Override
    public void process(WatchedEvent event) {
        if (event.getType() == Event.EventType.NodeChildrenChanged) {
            try {
                // Update the local nodes set based on the current children nodes
                checkNodes();
                // Register watcher again for future child node changes
                zooKeeper.getChildren(parentZNode, this);
            } catch (Exception e) {
                e.printStackTrace();
            }
        }
    }

    private void checkNodes() throws KeeperException, InterruptedException {
        // Get the current children nodes from ZooKeeper
        Set<String> currentNodes = new HashSet<>(zooKeeper.getChildren(parentZNode, false));

        // Identify nodes that have left
        Set<String> leftNodes = new HashSet<>(nodes.keySet());
        leftNodes.removeAll(currentNodes);

        // Identify nodes that have joined
        Set<String> joinedNodes = new HashSet<>(currentNodes);
        joinedNodes.removeAll(nodes.keySet());

        // Handle nodes that have left
        for (String node : leftNodes) {
            handleNodeLeave(nodes.remove(node));
        }

        // Handle nodes that have joined
        for (String node : joinedNodes) {
            byte[] data = zooKeeper.getData(parentZNode + "/" + node, false, null);
            Server server = Server.deserialize(data);
            nodes.put(node, server);
            handleNodeJoin(server);
        }
    }

    /**
     * Method to be called when a new node registers with the ensemble.
     *
     * @param newNode the new node that has joined the ensemble.
     */
    public void handleNodeJoin(Server newNode) throws InterruptedException, KeeperException {
        logger.info("New storage node added to cluster: {}", newNode);
        serverRing.addServer(newNode);
    }

    /**
     * Method to be called when a node leaves the ensemble (for example, on failure).
     *
     * @param node the node that has left the ensemble.
     */
    public void handleNodeLeave(Server node) {
        logger.info("Storage node removed from cluster: {}", node);
        serverRing.removeServer(node);
    }
}
