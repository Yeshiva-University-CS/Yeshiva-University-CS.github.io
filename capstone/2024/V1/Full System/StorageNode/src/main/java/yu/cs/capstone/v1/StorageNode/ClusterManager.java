package yu.cs.capstone.v1.StorageNode;

import com.google.inject.Inject;
import com.google.inject.Singleton;
import lombok.SneakyThrows;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.apache.zookeeper.*;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;

import java.io.IOException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

@Singleton
public class ClusterManager implements Watcher {

    // Zookeeper settings ########################################################
    private static final String connectString = "zookeeper"; // ZooKeeper server address
    private static final int sessionTimeout = 3000; // Session timeout in milliseconds
    private final static String parentZNode = "/storageNodes"; // Parent znode for cluster nodes
    // ###########################################################################

    private final Server node;
    private final ServerRing serverRing;
    private final Replicator replicator;
    private final Logger logger;

    private ZooKeeper zooKeeper;
    private String currentNode;
    private final Map<String, Server> nodes = new HashMap<>();

    @Inject
    public ClusterManager(Server server, ServerRing serverRing, Replicator replicator) {
        this.node = server;
        this.serverRing = serverRing;
        this.replicator = replicator;
        this.logger = LogManager.getLogger();
    }

    /**
     * Connects to the ZooKeeper server and starts the cluster manager.
     *
     * @throws Exception if an error occurs while starting the cluster manager.
     */
    public void start() throws IOException, InterruptedException, KeeperException {
        this.zooKeeper = new ZooKeeper(connectString, sessionTimeout, this);

        try { // Try to create parent znode
            zooKeeper.create(parentZNode, null, ZooDefs.Ids.OPEN_ACL_UNSAFE, CreateMode.PERSISTENT);
        } catch (KeeperException.NodeExistsException e) {
            // Node already exists, so proceed
        }

        // Create an ephemeral znode for this node
        this.currentNode = zooKeeper.create(parentZNode + "/node-" + node.getId(), node.serialize(), ZooDefs.Ids.OPEN_ACL_UNSAFE, CreateMode.EPHEMERAL);
        System.out.println("ZNode created: " + currentNode);

        // Add existing nodes to the nodesSet
        for (String node : zooKeeper.getChildren(parentZNode, false)) {
            byte[] data = zooKeeper.getData(parentZNode + "/" + node, false, null);
            Server server = Server.deserialize(data);
            nodes.put(node, server);
            logger.info("Detected storage node: {}", node);
            serverRing.addServer(server);
        }

        // Register watcher for child nodes under the parent znode
        zooKeeper.getChildren(parentZNode, this);
    }

    @SneakyThrows
    public void stop() {
        if (zooKeeper != null && currentNode != null) {
            // Delete the ephemeral znode to signal node shutdown
            zooKeeper.delete(currentNode, -1);
            zooKeeper.close();
            System.out.println("ZNode removed: " + currentNode);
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
        logger.info("Detected new storage node: {}", newNode);

        serverRing.addServer(newNode);

        // Replicate the files that should be stored on the new node
        Server nextNode = serverRing.getServerAfter(newNode);
        if (this.node.equals(nextNode)) { // if the node is directly before me:
            logger.info("Sending files back to new node: {}", newNode);
            replicator.sendAllFiles(newNode);
        }
    }

    /**
     * Method to be called when a node leaves the ensemble (for example, on failure).
     *
     * @param node the node that has left the ensemble.
     */
    public void handleNodeLeave(Server node) {
        logger.info("Detected storage node leaving: {}", node);

        boolean nodeIsBefore, nodeIsAfter;
        synchronized (serverRing) {
            nodeIsBefore = serverRing.getServerAfter(node).equals(this.node); // failed node is directly before me
            nodeIsAfter = serverRing.getServerAfter(this.node).equals(node); // failed node is directly after me
            serverRing.removeServer(node);
        }

        // TODO: re-Replicate the files that were stored on the failed node
        /*
          THE NODE RIGHT BEFORE THE FAILED NODE:
            for each of its files:
                if failed node held a replica of the file:
                    replicate the file to the next node
                    (just replicate to the last replica unless that is me)

          THE NODE RIGHT AFTER THE FAILED NODE:
            for each of its files:
                if the failed node was the primary for the file (it hashed to the old nodes hash):
                    replicate the file to the new last replica
         */
        if (nodeIsAfter) {
            logger.info("Re-replicating files that were on failed node: {}", node);
            replicator.reReplicateFiles();
        } else if (nodeIsBefore) {
            logger.info("Re-replicating files that were primary on failed node: {}", node);
            replicator.reReplicateFiles(node);
        }
    }
}
