package yu.cs.capstone.v1.StorageNode;

import com.google.inject.Guice;
import com.google.inject.Injector;
import yu.cs.capstone.v1.StorageNode.DependencyInjection.StorageNodeModule;
import yu.cs.capstone.v1.StorageNode.DependencyInjection.ThreadManager;

public class Main {
    public static void main(String[] args) throws Exception {
        Injector injector = Guice.createInjector(new StorageNodeModule());

        ThreadManager tm = injector.getInstance(ThreadManager.class);
        tm.start();
    }
}