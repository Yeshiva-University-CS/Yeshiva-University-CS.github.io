package yu.cs.capstone.v1.StorageNode.DependencyInjection;

import com.google.inject.Inject;
import com.google.inject.Provider;
import yu.cs.capstone.v1.Server;

public class ServerProvider implements Provider<Server> {

    private final Server instance;

    @Inject
    public ServerProvider() {
        String host = System.getenv("NODE_HOST");
        int port = Integer.parseInt(System.getenv("NODE_PORT"));
        long id = Long.parseLong(System.getenv("NODE_ID"));

        this.instance = new Server(host, port, id);
    }

    @Override
    public Server get() {
        return instance;
    }
}