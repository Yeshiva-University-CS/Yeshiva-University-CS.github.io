package yu.cs.capstone.v1.StorageNode.DependencyInjection;

import com.google.inject.AbstractModule;
import com.google.inject.Singleton;
import yu.cs.capstone.v1.Server;
import yu.cs.capstone.v1.ServerRing;
import yu.cs.capstone.v1.StorageNode.CleanupThread;
import yu.cs.capstone.v1.StorageNode.Replicator;
import yu.cs.capstone.v1.StorageNode.StorageNode;

import java.io.File;

public class StorageNodeModule extends AbstractModule {
    @Override
    protected void configure() {
        bind(Server.class).toProvider(ServerProvider.class).in(Singleton.class);
        bind(StorageNode.class).in(Singleton.class);
        bind(Replicator.class).in(Singleton.class);
        bind(CleanupThread.class).in(Singleton.class);
        bind(ServerRing.class).toInstance(new ServerRing());
        bind(File.class).toInstance(new File("file_storage"));
        bind(ThreadManager.class).asEagerSingleton();
    }
}