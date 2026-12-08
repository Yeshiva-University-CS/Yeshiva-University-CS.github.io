package yu.cs.capstone.v1.StorageNode.DependencyInjection;

import com.google.inject.Inject;
import com.google.inject.Singleton;
import org.apache.zookeeper.KeeperException;
import yu.cs.capstone.v1.StorageNode.CleanupThread;
import yu.cs.capstone.v1.StorageNode.ClusterManager;
import yu.cs.capstone.v1.StorageNode.StorageNode;

import java.io.IOException;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

@Singleton
public class ThreadManager {
    private final StorageNode storageNode;
    private final CleanupThread cleanupThread;
    private final ClusterManager clusterManager;

    private final ScheduledExecutorService scheduledExecutor = Executors.newSingleThreadScheduledExecutor();

    @Inject
    public ThreadManager(StorageNode storageNode, CleanupThread cleanupThread, ClusterManager clusterManager) {
        this.storageNode = storageNode;
        this.cleanupThread = cleanupThread;
        this.clusterManager = clusterManager;
    }

    public void start() throws IOException, InterruptedException, KeeperException {
        storageNode.start();
        clusterManager.start();
        scheduledExecutor.scheduleAtFixedRate(cleanupThread, 3, 3, TimeUnit.MINUTES);
    }
}
