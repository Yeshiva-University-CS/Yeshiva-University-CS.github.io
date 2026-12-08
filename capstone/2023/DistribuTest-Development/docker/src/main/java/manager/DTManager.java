package manager;

import clusterconfig.DTNodeConfig;
import clustermanagement.Node;
import command.CommandDispatcher;
import clustermanagement.ClusterManager;
import clusterconfig.DTClusterConfig;
import logging.LogAggregator;
import message.ProxyMessage;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.IOException;
import java.util.List;

public class DTManager {

    final public Logger logger = LogManager.getLogger(DTManager.class);
    private final DTClusterConfig cluster;
    private final ClusterManager clusterManager;
    private final CommandDispatcher commandDispatcher;
    private final LogAggregator logAggregator;

    public DTManager(DTClusterConfig cluster,
                     ClusterManager clusterManager,
                     LogAggregator logAggregator,
                     CommandDispatcher commandDispatcher) {
        this.cluster = cluster;
        this.clusterManager = clusterManager;
        this.logAggregator = logAggregator;
        this.commandDispatcher = commandDispatcher;
    }

    public void start() {
        this.clusterManager.initializeCluster(this.cluster);
    }

    public void stop() {
        this.logAggregator.close();
        this.clusterManager.terminateCluster();
    }

    public void sendCommand(ProxyMessage command, DTNodeConfig config) throws IOException {
        Node node = this.clusterManager.getNodes().get(config);
        logger.info("Sending command {} to proxy {}", command, node.getProxyAddress());
        try {
            this.commandDispatcher.send(command, node.getProxyAddress());
        } catch (IOException e) {
            logger.error("Failed to send command {} to proxy {}", command, node.getProxyAddress());
            throw e;
        }
    }

    public void listen(String topic) {
        this.logAggregator.subscribe(topic);
    }

    public Node getNode(DTNodeConfig config){
        return this.clusterManager.getNodes().get(config);
    }

    /**
     * Aggregates all the logs from Kafka, adding them to a collection of logs to be processed.
     */
    public void aggregateLogs(boolean afterCheckpoint) {
        this.logAggregator.aggregateLogs(afterCheckpoint);
    }

    /**
     * Clears all the logs from Kafka. Method should be called to remove
     */
    public void clearLogs() {
        this.logAggregator.clearLogs();
    }

    /**
     * Returns a list of nodes with the given state.
     * @param state the state to filter by
     * @return a list of nodes with the given state
     */
    public List<String> getNodesWithState(int state) {
        return this.logAggregator.getAggregatedLogs(state);
    }

}
