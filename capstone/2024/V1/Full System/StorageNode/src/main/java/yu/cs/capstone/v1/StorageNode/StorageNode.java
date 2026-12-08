package yu.cs.capstone.v1.StorageNode;

import com.google.inject.Inject;
import com.google.inject.Singleton;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import yu.cs.capstone.v1.Server;

import java.io.*;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Files;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import static yu.cs.capstone.v1.Utils.transferBytes;

/**
 * This class is the logic for the storage node.
 * Files are given to it, which it stores in its local file system.
 * It also has the ability to retrieve files from its local file system.
 */
@Singleton
public class StorageNode extends Thread {

    private final Server server;
    private final File storageDirectory;
    private final Replicator replicator;
    private final CleanupThread cleanupThread;
    private final Logger logger = LogManager.getLogger();

    private final ExecutorService executor = Executors.newFixedThreadPool(10);

    @Inject
    public StorageNode(Server server, File storageDirectory, Replicator replicator, CleanupThread cleanupThread) {
        this.server = server;
        this.storageDirectory = storageDirectory;
        this.replicator = replicator;
        this.cleanupThread = cleanupThread;

        // create storage directory if it doesn't exist
        storageDirectory.mkdirs();
    }

    @Override
    public void run() {
        logger.info("Storage node started on port {}", server.getPort());

        try (ServerSocket serverSocket = new ServerSocket(server.getPort())) {
            while (!this.isInterrupted()) {
                Socket clientSocket = serverSocket.accept();
                executor.submit(() -> handleRequest(clientSocket));
            }
        } catch (IOException e) {
            logger.error("I/O error occurred while waiting for connection.", e);
        } finally {
            executor.shutdown();
        }
    }

    private void handleRequest(Socket clientSocket) {
        logger.info("Handling request from {}:{}", clientSocket.getInetAddress(), clientSocket.getPort());
        try {
            MessageHeader header = readHeader(clientSocket);
            switch (header.getMessageType()) {
                case PUT, PUT_REPLICA -> handlePutRequest(clientSocket, header);
                case GET -> handleGetRequest(clientSocket, header);
                default -> logger.error("Unhandled message type: {}", header.getMessageType());
            }
        } catch (IOException e) {
            logger.error("I/O error occurred while handling request.", e);
        } finally {
            try {
                clientSocket.close();
            } catch (IOException e) {
                throw new RuntimeException(e);
            }
        }
    }

    private MessageHeader readHeader(Socket clientSocket) throws IOException {
        byte[] headerBytes = clientSocket.getInputStream().readNBytes(MessageHeader.HEADER_SIZE);
        return new MessageHeader(headerBytes);
    }

    private void handlePutRequest(Socket clientSocket, MessageHeader header) {
        logger.debug("Received PUT request for file {}", header.getFileID());
        boolean errorOccurred = false;

        // read file and store it
        long fileSize = header.getContentLength();
        File file = new File(storageDirectory, header.getFileID().toString());
        try (FileOutputStream fos = new FileOutputStream(file)) {
            InputStream in = clientSocket.getInputStream();
            transferBytes(in, fos, fileSize);
        } catch (IOException e) {
            logger.error("I/O error occurred while reading from connection or writing to file.", e);
            errorOccurred = true;
        }

        // replicate file
        boolean requiresReplication = header.getMessageType() == MessageHeader.MessageType.PUT;
        if (requiresReplication) {
            boolean success = replicator.replicateFile(header);
            if (!success) logger.error("Failed to replicate file");
        }

        // send response
        MessageHeader responseHeader = new MessageHeader(MessageHeader.MessageType.ACK, header.getFileID(), 0, header.getRequestID(), errorOccurred);
        try (OutputStream out = clientSocket.getOutputStream()) {
            out.write(responseHeader.getNetworkPayload());
        } catch (IOException e) {
            logger.error("I/O error occurred while sending response.", e);
        }
    }

    private void handleGetRequest(Socket clientSocket, MessageHeader header) {
        logger.debug("Received GET request for file {}", header.getFileID());
        File file = new File(storageDirectory, header.getFileID().toString());
        if (file.exists()) {
            try (OutputStream out = clientSocket.getOutputStream()) {
                MessageHeader responseHeader = new MessageHeader(MessageHeader.MessageType.ACK, header.getFileID(), file.length(), header.getRequestID(), false);
                out.write(responseHeader.getNetworkPayload());
                Files.copy(file.toPath(), out);
            } catch (IOException e) {
                logger.error("I/O error occurred while reading from file or writing to connection.", e);
            }
        } else {
            // send error message
            MessageHeader responseHeader = new MessageHeader(MessageHeader.MessageType.ACK, header.getFileID(), file.length(), header.getRequestID(), true);
            try (OutputStream out = clientSocket.getOutputStream()) {
                out.write(responseHeader.getNetworkPayload());
            } catch (IOException e) {
                logger.error("I/O error occurred while sending response.", e);
            }
        }
    }

}
