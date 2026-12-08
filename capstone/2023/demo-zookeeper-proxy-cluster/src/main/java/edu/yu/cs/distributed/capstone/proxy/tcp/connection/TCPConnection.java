package edu.yu.cs.distributed.capstone.proxy.tcp.connection;

import edu.yu.cs.distributed.capstone.proxy.connection.Connection;
import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationPrinter;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.*;

public class TCPConnection implements Connection {

    private final NotificationPrinter printer;
    private final Socket client;
    private final String nodeHost;
    private final int nodePort;

    public TCPConnection(NotificationPrinter printer, Socket client, String nodeHost, int nodePort) {
        this.printer = printer;
        this.client = client;
        this.nodeHost = nodeHost;
        this.nodePort = nodePort;
    }

    /**
     * Runs this operation.
     */
    @Override
    public void run() {
        StringBuilder log = new StringBuilder("Accepted connection {"+client+"}");
        System.out.println(log);
        Socket node = null;
        while(node == null){
            try {
                node = connectToMyNode();
            }catch (IOException ignored){ }
        }
        try{

            Thread clientToNode = createExchange(client.getInputStream(), node.getOutputStream());
            Thread nodeToClient = createExchange(node.getInputStream(), client.getOutputStream());

            startExchange(clientToNode, nodeToClient);

            awaitExchange(clientToNode, nodeToClient);

            closeExchange(client, node);

            log.setLength(0);
            log.append("Sent node response to client");
            System.out.println(log);

        }catch (IOException | InterruptedException e){
            throw new RuntimeException(e);
        }
    }

    private void closeExchange(Socket client, Socket node) throws IOException {
        if(client.isConnected()) client.close();
        if(node.isConnected()) node.close();
    }

    private void awaitExchange(Thread client, Thread node) throws InterruptedException {
        client.join();
        node.join();
    }

    private void startExchange(Thread client, Thread node){
        client.start();
        node.start();
    }

    private Thread createExchange(InputStream in, OutputStream out){
        return new Thread(new TCPExchange(printer, in, out));
    }

    private Socket connectToMyNode() throws IOException {
        InetSocketAddress addr = new InetSocketAddress(nodeHost, nodePort);
        Socket node = new Socket();
        node.setTcpNoDelay(true);
        node.setKeepAlive(true);
        node.connect(addr);
        return node;
    }
}
