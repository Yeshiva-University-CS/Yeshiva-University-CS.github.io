package com.dt.proxy.server;

import message.ProxyMessage;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.Ignore;
import org.junit.Test;

import message.NodeMessage;
import message.impl.NodeMessageImpl;

import java.io.*;
import java.net.*;

public class DTProxyServerTest {

    private static final Logger logger = LogManager.getLogger(DTProxyServerTest.class);

    private static final int proxyServerTcpPort = 9000;
    private static final int proxyServerUdpPort = 9001;

    private static final int clientAPort = 9002;
    private static final int clientBPort = 9003;

    private static final int MAX_DATAGRAM_LENGTH = 4096;
    @Ignore
    @Test
    public void testDTProxyServer()
            throws InterruptedException {

        DTProxyServer proxyServer = new DTProxyServer(proxyServerTcpPort, proxyServerUdpPort);
        new Thread(proxyServer::run).start();

        Thread.sleep(1000);

        // Create a thread for client code (Client A) to create socket to peer server (Client B).
        // To be intercepted by Client A's proxy server.
        Thread clientA = new Thread(cliSendMessageToProxyServerUDP(message1), "Node-A");
        Thread clientB = new Thread(peerClientEchoMessageBackToPeerUDP(message2), "Node-B");

        clientA.start();
        clientB.start();

        clientA.join();
        clientB.join();
    }

    private Runnable cliSendMessageToProxyServer(NodeMessage message) {
        return () -> {
            try {
                try (Socket socket = new Socket("localhost", proxyServerTcpPort)) {
                    OutputStream output = socket.getOutputStream();

                    // Send message to proxy server
                    output.write(message.getNetworkPayload());

                    InputStream input = socket.getInputStream();
                    ObjectInputStream objInput = new ObjectInputStream(input);

                    // Receive message from proxy server
                    Object o = objInput.readObject();
                    NodeMessage nodeMessage = null;

                    if (o instanceof NodeMessage) {
                        nodeMessage = (NodeMessage) o;
                    }

                    assert nodeMessage != null;

                    logger.info("Node A received message from proxy server: ");
                    logger.info(nodeMessage);
                    logger.info(new String(nodeMessage.getMessagePayload()));
                }
            } catch (Exception e) {
                e.printStackTrace();
            }
        };
    }

    private Runnable peerClientEchoMessageBackToPeer(NodeMessage message) {
        return () -> {
            try {
                try (ServerSocket serverSocket = new ServerSocket(message.getSource().getPort())) {
                    Socket socket = serverSocket.accept();
                    InputStream input = socket.getInputStream();
                    ObjectInputStream objInput = new ObjectInputStream(input);

                    // Receive message from proxy server
                    Object o = objInput.readObject();
                    NodeMessage nodeMessage = null;

                    if (o instanceof ProxyMessage) {
                        nodeMessage = ((ProxyMessage) o).getMessage();
                    }
                    if (o instanceof NodeMessage) {
                        nodeMessage = (NodeMessage) o;
                    }

                    assert nodeMessage != null;

                    logger.info("Node B received message from proxy server: ");
                    logger.info(nodeMessage);
                    logger.info(new String(nodeMessage.getMessagePayload()));

                    // Echo message back to peer client
                    OutputStream output = socket.getOutputStream();
                    output.write(message.getNetworkPayload());
                }
            } catch (Exception e) {
                e.printStackTrace();
            }
        };
    }

    private Runnable cliSendMessageToProxyServerUDP(NodeMessage message) {
        return () -> {
            try {
                SocketAddress address = new InetSocketAddress(proxyServerUdpPort);
                try (DatagramSocket socket = new DatagramSocket()) {
                    socket.setReuseAddress(true);
                    // Send message to proxy server
                    socket.connect(address);
                    DatagramPacket packet = new DatagramPacket(message.getNetworkPayload(), message.getNetworkPayload().length, address);
                    socket.send(packet);

                    // Receive message from proxy server
                    DatagramPacket packet1 = datagramPacket();

                    try (DatagramSocket socket1 = new DatagramSocket(message.getSource().getPort())) {
                        socket1.receive(packet1);

                        ObjectInputStream objInput = new ObjectInputStream(new ByteArrayInputStream(packet1.getData()));
                        // Receive message from proxy server
                        Object o = objInput.readObject();
                        NodeMessage nodeMessage = null;

                        if (o instanceof NodeMessage) {
                            nodeMessage = (NodeMessage) o;
                        }

                        assert nodeMessage != null;

                        logger.info("Node A received message from proxy server:");
                        logger.info(nodeMessage);
                        logger.info(new String(nodeMessage.getMessagePayload()));
                    }
                }
            } catch (Exception e) {
                e.printStackTrace();
            }
        };
    }

    private Runnable peerClientEchoMessageBackToPeerUDP(NodeMessage message) {
        return () -> {
            try {
                SocketAddress address = new InetSocketAddress(message.getSource().getPort());
                try (DatagramSocket socket = new DatagramSocket(address)) {
                    DatagramPacket packet = datagramPacket();

                    // Receive message from proxy server
                    socket.receive(packet);
                    ObjectInputStream objInput = new ObjectInputStream(new ByteArrayInputStream(packet.getData()));
                    Object o = objInput.readObject();
                    NodeMessage nodeMessage = null;

                    if (o instanceof ProxyMessage) {
                        nodeMessage = ((ProxyMessage) o).getMessage();
                    }
                    if (o instanceof NodeMessage) {
                        nodeMessage = (NodeMessage) o;
                    }

                    assert nodeMessage != null;

                    logger.info("Node B received message from proxy server: ");
                    logger.info(nodeMessage);
                    logger.info(new String(nodeMessage.getMessagePayload()));

                    // Echo message back to peer client
                    DatagramPacket packet1 = new DatagramPacket(
                            message.getNetworkPayload(),
                            message.getNetworkPayload().length,
                            new InetSocketAddress(proxyServerUdpPort)
                    );
                    socket.send(packet1);
                }
            } catch (Exception e) {
                e.printStackTrace();
            }
        };
    }


    public static NodeMessage message1 = new NodeMessageImpl()
            .addSourceHost("localhost")
            .addSourcePort(clientAPort)
            .addDestinationHost("0.0.0.0")
            .addDestinationPort(clientBPort)
            .addState(1)
            .addPayload("Hello Node-B. This is Node-A".getBytes());

    public static NodeMessage message2 = new NodeMessageImpl()
            .addSourceHost("localhost")
            .addSourcePort(clientBPort)
            .addDestinationHost("0.0.0.0")
            .addDestinationPort(clientAPort)
            .addState(1)
            .addPayload("Hello Node-A. This is Node-B".getBytes());

            

    private static DatagramPacket datagramPacket() {
        return new DatagramPacket(new byte[MAX_DATAGRAM_LENGTH], MAX_DATAGRAM_LENGTH);
    }
}