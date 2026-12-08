package edu.yu.cs.distributed.capstone.proxy.tcp;

import java.net.Socket;
import java.io.IOException;
import java.net.ServerSocket;
import edu.yu.cs.distributed.capstone.proxy.Proxy;
import edu.yu.cs.distributed.capstone.proxy.connection.*;
import edu.yu.cs.distributed.capstone.proxy.filter.Filter;
import edu.yu.cs.distributed.capstone.proxy.tcp.connection.TCPConnection;
import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationPrinter;

public class TCPProxy implements Proxy {

    private final Filter filter;
    private final NotificationPrinter printer;
    private final ConnectionManager connectionManager;
    private final String nodeHost;
    private final int nodePort ;
    private final int port;



    public TCPProxy(int port, String nodeHost, int nodePort,
                    ConnectionManager connectionManager,
                    NotificationPrinter printer,
                    Filter filter) {
        this.connectionManager = connectionManager;
        this.filter = filter;
        this.printer = printer;
        this.nodeHost = nodeHost;
        this.nodePort = nodePort;
        this.port = port;
    }

    public void listen() {

        // start the proxy
        try (ServerSocket serverSocket = new ServerSocket(port)){
            System.out.println("Proxy Server Listening...");
            while (true) {
                // accept connections from other zookeeper peers
                Socket client = serverSocket.accept();
                // create and execute a new handler to send the message to its zookeeper node
                //      TODO this is where we can add filters to stop/inject messages
                Connection connection = new TCPConnection(printer, client, nodeHost, nodePort);

                boolean isFiltered = filter.apply(connection);

                if(!isFiltered)
                    connectionManager.openConnection(connection);
            }
        } catch (IOException ex) {
            System.out.println("Proxy exception: " + ex.getMessage());
            ex.printStackTrace();
        }
    }
}
