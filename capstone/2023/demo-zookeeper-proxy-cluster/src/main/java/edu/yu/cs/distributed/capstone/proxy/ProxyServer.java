package edu.yu.cs.distributed.capstone.proxy;

import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.*;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class ProxyServer implements Runnable {

    /* proxy server info */
    private final String serverName;
    private final String PROXY_HOST;
    private final int PROXY_PORT;

    /* zookeeper node info */
    private final String ZOO_NODE_HOST;
    private final int ZOO_NODE_PORT;

    /* handles requests sent to zookeeper node */
    private final Executor threadPool = Executors.newFixedThreadPool(5);

    public ProxyServer(String serverName,
                       String proxyHost, int proxyPort,
                       String zooNodeHost, int zooNodePort) {

        this.serverName = serverName;
        this.PROXY_HOST = proxyHost;
        this.PROXY_PORT = proxyPort;
        this.ZOO_NODE_HOST = zooNodeHost;
        this.ZOO_NODE_PORT = zooNodePort;
    }

    @Override
    public void run(){
        // start the proxy
        try (ServerSocket serverSocket = new ServerSocket(PROXY_PORT)){
            while (true) {
                // accept connections from other zookeeper peers
                Socket client = serverSocket.accept();
                // create and execute a new handler to send the message to its zookeeper node
                //      - TODO this is where we can add filters to stop/inject messages
                ProxyServerHandler peerServerHandler = new ProxyServerHandler(client);
                threadPool.execute(peerServerHandler);
            }
        } catch (IOException ex) {
            System.out.println(serverName+" exception: " + ex.getMessage());
            ex.printStackTrace();
        }
    }

    private Socket connectToMyZNode(){
        Socket myZNode;
        InetSocketAddress addr = null;
        // note on this in isWildcardAddress() method
        if (!isWildcardAddress(ZOO_NODE_HOST)) {
            addr = new InetSocketAddress(ZOO_NODE_HOST, ZOO_NODE_PORT);
        }
        assert addr != null;
        System.out.println(serverName+": addr{host="+addr.getHostString()+", port="+addr.getPort()+"}");
        try {
            myZNode = new Socket();
            myZNode.setTcpNoDelay(true);
            myZNode.setKeepAlive(true);
            // connect to our zookeeper node
            myZNode.connect(addr);
            return myZNode;
        }catch (IOException e){
            System.out.println(serverName+": Couldn't connect to znode");
            throw new RuntimeException(e);
        }
    }


    /**
     * source: <a href="https://github.com/apache/zookeeper/blob/ac219cef2ad7999fc95c8fd4eb3b945ba37abd43/zookeeper-server/src/main/java/org/apache/zookeeper/server/quorum/QuorumCnxManager.java#L1154">...</a>
     * Returns true if the specified hostname is a wildcard address,
     * like 0.0.0.0 for IPv4 or :: for IPv6
     *
     * (the function is package-private to be visible for testing)
     */
    static boolean isWildcardAddress(final String hostname) {
        try {
            return InetAddress.getByName(hostname).isAnyLocalAddress();
        } catch (UnknownHostException e) {
            // if we can not resolve, it can not be a wildcard address
            return false;
        }
    }

    // TODO this method is throwing an error when trying to connect to its own zookeeper node
    public synchronized byte[] sendToMyZookeeperNode(byte[] zookeeperPayload) throws IOException {
        try(Socket myZNode = connectToMyZNode()){
            myZNode.getOutputStream().write(zookeeperPayload);
            myZNode.getOutputStream().flush();
            return myZNode.getInputStream().readAllBytes();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    } // end sendToZookeeperNode



    class ProxyServerHandler implements Runnable {

        private final Socket otherZNode;

        ProxyServerHandler(Socket otherZNode) {
            this.otherZNode = otherZNode;
        }

        @Override
        public void run() {
            DataInputStream in = null;
            DataOutputStream os = null;
            try {
                in = new DataInputStream(otherZNode.getInputStream());
                os = new DataOutputStream(otherZNode.getOutputStream());

                // read the incoming message from the other zookeeper node
                byte[] payload = in.readAllBytes();
                System.out.println(serverName+": " + new String(payload));

                // send it to our zookeeper node
                byte[] response = sendToMyZookeeperNode(payload);
                os.write(response);
                os.flush();

            } catch (IOException e) {
                throw new RuntimeException(e);
            } finally {
                try {
                    if (os != null) {
                        os.close();
                    }
                    if (in != null) {
                        in.close();
                        otherZNode.close();
                    }
                } catch (IOException e) {
                    e.printStackTrace();
                }
            }
        }
    } // end ProxyServerHandler

} // end ProxyServer
