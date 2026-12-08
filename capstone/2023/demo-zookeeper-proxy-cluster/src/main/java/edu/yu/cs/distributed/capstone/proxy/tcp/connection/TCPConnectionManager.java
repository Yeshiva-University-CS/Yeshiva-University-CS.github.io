package edu.yu.cs.distributed.capstone.proxy.tcp.connection;

import edu.yu.cs.distributed.capstone.proxy.connection.Connection;
import edu.yu.cs.distributed.capstone.proxy.connection.ConnectionManager;

import java.util.concurrent.Executor;

public class TCPConnectionManager implements ConnectionManager {

    private final Executor executor;

    public TCPConnectionManager(Executor executor) {
        this.executor = executor;
    }

    @Override
    public void openConnection(Connection connection){
        executor.execute(connection);
    }

}
