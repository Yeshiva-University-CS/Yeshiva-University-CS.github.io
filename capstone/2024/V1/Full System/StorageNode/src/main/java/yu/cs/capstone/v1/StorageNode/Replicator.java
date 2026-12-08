package yu.cs.capstone.v1.StorageNode;

import com.google.inject.Inject;
import com.google.inject.Singleton;
import lombok.RequiredArgsConstructor;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;
import yu.cs.capstone.v1.Utils;

import java.io.*;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

@Singleton
public class Replicator {
    private static final int NUM_THREADS = 4;
    private static final int NUM_REPLICAS = 3;

    private final Server node;
    private final ServerRing serverRing;
    private final File storageDirectory;
    private final Logger logger;

    private final ExecutorService executorService = Executors.newFixedThreadPool(NUM_THREADS);

    @Inject
    public Replicator(Server server, ServerRing serverRing, File storageDirectory) {
        this.node = server;
        this.serverRing = serverRing;
        this.storageDirectory = storageDirectory;
        this.logger = LogManager.getLogger();
    }

    public boolean replicateFile(MessageHeader messageHeader) {
        // Get the next nodes in the ring to replicate to
        int nextHash = node.getServerHash() + 1;
        List<Server> replicaServers = serverRing.getNextKServers(nextHash, NUM_REPLICAS - 1); // -1 since we already have the file

        List<ReplicationTask> tasks = replicaServers.stream().map(server -> new ReplicationTask(server, messageHeader)).toList();
        try {
            return executorService.invokeAny(tasks);
        } catch (InterruptedException e) {
            return false;
        } catch (ExecutionException e) {
            throw new RuntimeException(e);
        }

        // TODO: what should happen if replications fails? Should we retry
    }

    /**
     * To handle a node failure.
     * this method re-replicates the files whose replicas were stored on the failed node to a new replica.
     */
    public void reReplicateFiles() {
        for (File file : storageDirectory.listFiles()) {
            int fileHash = Utils.hashFunction(file.getName());
            Server lastReplica = serverRing.getNextKServers(fileHash, NUM_REPLICAS).get(NUM_REPLICAS - 1);
            if (!lastReplica.equals(node)) {
                MessageHeader header = new MessageHeader(MessageHeader.MessageType.PUT_REPLICA, UUID.fromString(file.getName()), file.length());
                executorService.submit(new ReplicationTask(lastReplica, header));
            }
        }
    }

    /**
     * To handle a node failure.
     * this method re-replicates the files whose primary was the failed node to a new replica.
     */
    public void reReplicateFiles(Server failedNode) {
        for (File file : storageDirectory.listFiles()) {
            int fileHash = Utils.hashFunction(file.getName());

            boolean iAmPrimary = serverRing.getServer(fileHash).equals(node); // Am I the current primary for the file?
            boolean failedNodeWasPrimary = fileHash < failedNode.getServerHash() && iAmPrimary; // the file used to hash to the failed node but now it hashes to me

            if (failedNodeWasPrimary) {
                Server lastReplica = serverRing.getNextKServers(fileHash, NUM_REPLICAS).get(NUM_REPLICAS - 1);
                MessageHeader header = new MessageHeader(MessageHeader.MessageType.PUT_REPLICA, UUID.fromString(file.getName()), file.length());
                executorService.submit(new ReplicationTask(lastReplica, header));
            }
        }
    }

    /**
     * Send all my files that belong on the specified node to the specified node
     *
     * @param node the node to send the files to
     */
    protected void sendAllFiles(Server node) {
        FilenameFilter filter = (dir, name) -> serverRing.getNextKServers(Utils.hashFunction(name), NUM_REPLICAS).contains(node);
        for (File file : storageDirectory.listFiles(filter)) {
            MessageHeader header = new MessageHeader(MessageHeader.MessageType.PUT_REPLICA, UUID.fromString(file.getName()), file.length());
            executorService.submit(new ReplicationTask(node, header));
        }
    }

    /**
     * When run, a ReplicationTask replicates a single file — specified in the messageHeader — to the given server.
     */
    @RequiredArgsConstructor
    private class ReplicationTask implements Callable<Boolean> {
        private final Server server;
        private final MessageHeader messageHeader;

        public Boolean call() {
            logger.info("Replicating file {} to server {}", messageHeader.getFileID(), server.getId());

            // Copy the file to the replica server
            MessageHeader replicaHeader = new MessageHeader(MessageHeader.MessageType.PUT_REPLICA, messageHeader.getFileID(), messageHeader.getContentLength(), messageHeader.getRequestID());
            File file = new File(storageDirectory, messageHeader.getFileID().toString());
            InetSocketAddress address = server.getAddress();

            try (Socket socket = new Socket(address.getAddress(), address.getPort()); // connect to the storage node
                 OutputStream outToReplica = socket.getOutputStream();
                 InputStream inFromReplica = socket.getInputStream()) {
                logger.debug("Connected to replica storage node: {}", address);

                outToReplica.write(replicaHeader.getNetworkPayload());
                Files.copy(file.toPath(), outToReplica);

                // get response
                byte[] headerBytes = inFromReplica.readNBytes(MessageHeader.HEADER_SIZE);
                MessageHeader received = new MessageHeader(headerBytes);
                if (received.getMessageType() != MessageHeader.MessageType.ACK) {
                    return false;
                } else if (received.getErrorOccurred()) {
                    return false;
                }
            } catch (IOException e) {
                // TODO: implement retrys
                logger.error("Failed to replicate file to server {}. {}", server.getId(), e);
                return false;
            }
            return true;
        }
    }
}