package yu.cs.capstone.v1.DataRouter;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;
import yu.cs.capstone.v1.DataRouter.entity.FileMetadata;
import yu.cs.capstone.v1.DataRouter.repository.FileMetadataRepository;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;
import yu.cs.capstone.v1.StorageNode.MessageHeader;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicInteger;

import static yu.cs.capstone.v1.Utils.hashFunction;
import static yu.cs.capstone.v1.Utils.transferBytes;

@Service
public class DataRouter {

    private static final AtomicInteger requestID = new AtomicInteger(0);
    private final ServerRing serverRing;
    private final FileMetadataRepository fileMetadataRepository;
    private final Logger logger = LogManager.getLogger();

    @Autowired
    public DataRouter(ServerRing serverRing, FileMetadataRepository fileMetadataRepository) {
        this.serverRing = serverRing;
        this.fileMetadataRepository = fileMetadataRepository;
    }

    @Async
    public CompletableFuture<ResponseEntity<String>> handlePut(String bucket, String key, int contentLength, InputStream input) throws IOException {
        // generate UUID for object
        UUID fileID = UUID.randomUUID();
        fileMetadataRepository.save(new FileMetadata(bucket, key, fileID));

        // get primary server
        int fileHash = hashFunction(fileID);
        Server primary = serverRing.getServer(fileHash);
        InetSocketAddress address = primary.getAddress();

        int requestid = requestID.getAndIncrement();

        logger.info("""
                Sending file to storage node
                Bucket: {}
                Key: {}
                File ID: {}
                File Hash: {}
                Node Address: {}
                Request Id: {}""", bucket, key, fileID, fileHash, address, requestid);

        // send file to storage node
        try (Socket storageNodeSocket = new Socket(address.getAddress(), address.getPort()); // connect to the storage node
             OutputStream outToStorageNode = storageNodeSocket.getOutputStream();
             InputStream inFromStorageNode = storageNodeSocket.getInputStream()) {
            logger.debug("Connected to storage node: {}", address);

            MessageHeader messageHeader = new MessageHeader(MessageHeader.MessageType.PUT, fileID, contentLength, requestid);
            outToStorageNode.write(messageHeader.getNetworkPayload()); // send the request to the storage node

            // copy the file
            transferBytes(input, outToStorageNode, contentLength);
            logger.debug("File fully sent to storage node. Request ID: {}", requestid);

            byte[] headerBytes = inFromStorageNode.readNBytes(MessageHeader.HEADER_SIZE);
            MessageHeader received = new MessageHeader(headerBytes);
            if (received.getMessageType() != MessageHeader.MessageType.ACK) {
                return CompletableFuture.completedFuture(new ResponseEntity<>("Storage node did not acknowledge the message", HttpStatus.INTERNAL_SERVER_ERROR));
            } else if (received.getErrorOccurred()) {
                return CompletableFuture.completedFuture(new ResponseEntity<>("Storage node encountered an error while processing the message", HttpStatus.INTERNAL_SERVER_ERROR));
            } else {
                return CompletableFuture.completedFuture(new ResponseEntity<>("File uploaded successfully", HttpStatus.OK));
            }
        } catch (Exception e) {
            throw new RuntimeException("Failed to send message to storage node", e);
        }
    }

    public StreamingResponseBody handleGet(String bucket, String key) {
        /*
        TODO:
            - For now we are only accessing the file from the first replica with no fault tolerance
         */
        final int requestid = requestID.getAndIncrement();

        // get file ID
        Optional<FileMetadata> optionalFileMetaData = fileMetadataRepository.findByIdBucketNameAndIdFileName(bucket, key);
        if (optionalFileMetaData.isEmpty()) {
            return null;
        }
        UUID fileID = optionalFileMetaData.get().getFileId();

        // get primary server
        int fileHash = hashFunction(fileID);
        Server primary = serverRing.getServer(fileHash); // TODO: failover to next one
        InetSocketAddress address = primary.getAddress();

        logger.info("""
                Getting file from storage node
                Bucket: {}
                Key: {}
                File ID: {}
                File Hash: {}
                Node Address: {}
                Request Id: {}""", bucket, key, fileID, fileHash, address, requestid);

        try {
            Socket storageNodeSocket = new Socket(address.getAddress(), address.getPort());
            OutputStream outToStorageNode = storageNodeSocket.getOutputStream();
            InputStream inFromStorageNode = storageNodeSocket.getInputStream();

            logger.debug("Connected to storage node: {}", address);

            MessageHeader messageHeader = new MessageHeader(MessageHeader.MessageType.GET, fileID, 0, requestid);
            outToStorageNode.write(messageHeader.getNetworkPayload());
            outToStorageNode.flush();

            byte[] headerBytes = inFromStorageNode.readNBytes(MessageHeader.HEADER_SIZE);
            MessageHeader received = new MessageHeader(headerBytes);
            if (received.getMessageType() != MessageHeader.MessageType.ACK || received.getErrorOccurred()) {
                return null;
            }

            return out -> {
                try {
                    transferBytes(inFromStorageNode, out, received.getContentLength());
                } finally {
                    outToStorageNode.close();
                    inFromStorageNode.close();
                    storageNodeSocket.close();
                    logger.debug("File fully received from storage node. Request ID: {}", requestid);
                }
            };

        } catch (Exception e) {
            throw new RuntimeException("Failed to send message to storage node", e);
        }
    }

    public boolean objectExists(String bucketName, String key) {
        return fileMetadataRepository.existsById(new FileMetadata.FileMetadataId(bucketName, key));
    }
}