package yu.cs.capstone.v1.StorageNode;

import com.google.inject.Inject;
import com.google.inject.Singleton;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;
import yu.cs.capstone.v1.Utils;

import java.io.File;

/**
 * A thread that periodically cleans up old files.
 */
@Singleton
public class CleanupThread implements Runnable {

    private final Server node;
    private final File storageDirectory;
    private final ServerRing serverRing;
    private final Logger logger = LogManager.getLogger();

    @Inject
    public CleanupThread(Server server, File storageDirectory, ServerRing serverRing) {
        this.node = server;
        this.storageDirectory = storageDirectory;
        this.serverRing = serverRing;
    }

    @Override
    public void run() {
        logger.info("Cleanup thread running");
        // Loop over all files in the storage directory and delete those that are not needed
        for (File file : storageDirectory.listFiles()) {
            if (!isFileNeeded(file)) {
                if (file.delete()) {
                    logger.info("Deleted file {}", file.getName());
                }
            }
        }
    }

    private boolean isFileNeeded(File file) {
        int fileHash = Utils.hashFunction(file.getName());
        return serverRing.getNextKServers(fileHash, 3).contains(node);

        // TODO: in the future we can delete files that are no longer in the database (have been deleted or overwritten)
    }
}
