package edu.yu.cs.distributest.tcp;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.SocketAddress;
import java.net.SocketException;
import java.nio.ByteBuffer;
import java.nio.channels.SelectionKey;
import java.nio.channels.Selector;
import java.nio.channels.SocketChannel;
import java.util.Arrays;
import java.util.Iterator;

public class RawTCPProxy {

    private static final Logger logger = LogManager.getLogger(RawTCPProxy.class);
    private final int CLIENT_PORT;
    private final String REMOTE_HOST;
    private final int REMOTE_PORT;
    private static final int BUFFER_SIZE = 65535;
    private static final String INTERFACE_NAME = "eth0";

    public RawTCPProxy(int myPort, String otherHost, int otherPort) {
        this.CLIENT_PORT = myPort;
        this.REMOTE_HOST = otherHost;
        this.REMOTE_PORT = otherPort;
    }

    public void listen() throws IOException {
        // Create a selector
        logger.info("Starting Raw TCP Proxy...");
        Selector selector = Selector.open();

        // Open a raw socket to capture incoming packets
        NetworkInterface networkInterface = NetworkInterface.getByName(INTERFACE_NAME);
        if (networkInterface == null) {
            throw new SocketException("Network interface " + INTERFACE_NAME + " not found");
        }
        logger.info("Opening raw socket on {}", networkInterface);
        SocketChannel rawSocket = SocketChannel.open();
        rawSocket.setOption(java.net.StandardSocketOptions.SO_REUSEADDR, true);
        rawSocket.bind(new InetSocketAddress(CLIENT_PORT));
        rawSocket.configureBlocking(false);
        rawSocket.register(selector, SelectionKey.OP_READ);

        // Connect to the remote server
        logger.info("Connecting to remote server");
        Socket remoteSocket = new Socket(REMOTE_HOST, REMOTE_PORT);
        remoteSocket.setTcpNoDelay(true);
        remoteSocket.setKeepAlive(true);

        // Start the event loop
        ByteBuffer buffer = ByteBuffer.allocate(BUFFER_SIZE);
        while (true) {
            // Wait for events
            selector.select();
            logger.info("got event");

            // Process events
            Iterator<SelectionKey> iterator = selector.selectedKeys().iterator();
            while (iterator.hasNext()) {
                SelectionKey key = iterator.next();
                iterator.remove();
                logger.info("key={}",key);

                if (key.isReadable()) {
                    logger.info("is readable");
                    // Read data from the raw socket
                    rawSocket.read(buffer);
                    buffer.flip();
                    logger.info("bytes={}", Arrays.toString(buffer.array()));

                    // Modify the packet and forward it to the remote server
                    SocketChannel remoteChannel = remoteSocket.getChannel();
                    buffer.putInt(16, remoteChannel.socket().getLocalAddress().hashCode());
                    buffer.putInt(20, remoteChannel.socket().getLocalPort());
                    logger.info("modified bytes={}", Arrays.toString(buffer.array()));
                    remoteChannel.write(buffer);
                    buffer.clear();
                } else if (key.isWritable()) {
                    logger.info("is writable");
                    // Write data to the raw socket
                    SocketChannel remoteChannel = (SocketChannel) key.attachment();
                    remoteChannel.read(buffer);
                    buffer.flip();
                    logger.info("bytes={}", Arrays.toString(buffer.array()));

                    // Modify the packet and forward it to the client
                    InetAddress remoteAddressWithoutPort = InetAddress.getByAddress(buffer.array());
                    int remotePort = buffer.getShort(4) & 0xFFFF;
                    SocketAddress clientAddress = new InetSocketAddress(remoteAddressWithoutPort, remotePort);
                    buffer.putInt(12, clientAddress.hashCode());
                    logger.info("modified bytes={}", Arrays.toString(buffer.array()));
                    rawSocket.connect(clientAddress);
                    rawSocket.write(buffer);
                    buffer.clear();

                    // Update interest ops
                    if (buffer.hasRemaining()) {
                        key.interestOps(SelectionKey.OP_READ | SelectionKey.OP_WRITE);
                        key.attach(remoteChannel);
                    } else {
                        key.interestOps(SelectionKey.OP_READ);
                        key.attach(null);
                    }
                }
            }
        }
    }
}
