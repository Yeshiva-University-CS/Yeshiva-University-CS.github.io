package edu.yu.cs.distributest.tcp;

import edu.yu.cs.distributest.api.DTInetMessage;
import edu.yu.cs.distributest.api.DTMessage;
import edu.yu.cs.distributest.api.Destination;
import edu.yu.cs.distributest.api.InetDestination;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.util.concurrent.Executor;
import java.util.*;

import static java.util.Map.entry;

public class TCPProxy {
    private static final Logger logger = LogManager.getLogger(TCPProxy.class);
    private final int myPort;

    private final String otherHost;
    private final int otherPort;

    private final Executor executor;

    private Map<Destination, InetSocketAddress> proxies = Map.ofEntries(

            entry(new InetDestination("server", 9000),
                    new InetSocketAddress("server", 9090)),

            entry(new InetDestination("client", 9000),
                    new InetSocketAddress("client", 9090)),

            entry(new InetDestination("server", 9090),
                    new InetSocketAddress("server", 9000)),

            entry(new InetDestination("client", 9090),
                    new InetSocketAddress("client", 9000))
    );


    public TCPProxy(int myPort, String otherHost, int otherPort, Executor executor) {
        this.myPort = myPort;
        this.otherHost = otherHost;
        this.otherPort = otherPort;
        this.executor = executor;
    }


    public void listen(){
        // start the proxy
        try(ServerSocket serverSocket = new ServerSocket(this.myPort)){
            logger.info("TCP Proxy listening...");
            while(true) {
                // intercept both incoming and outgoing connection
                Socket client = serverSocket.accept();
                try {
                    InputStream in = client.getInputStream();
                    OutputStream out = client.getOutputStream();

                    logger.info("Received Connection From: {}", client);

                    // get the size of message
                    byte[] lenBytes = in.readNBytes(4);
                    ByteBuffer buffer = ByteBuffer.wrap(lenBytes);
                    int len = buffer.getInt();

                    // get message
                    byte[] response = new byte[len];
                    in.read(response);
                    DTMessage msg = new DTInetMessage(response);
                    logger.info("Intercepted Payload: {}", msg);

                    Destination dst = msg.getDestination();

                    InetSocketAddress target = new InetSocketAddress(dst.getHost(), dst.getPort()); //proxies.get(dst);

                    logger.info("Target: resolve={}, host={}, port={}",
                            target.isUnresolved(), target.getHostName(), target.getPort());

                    // connect to other server
                    Socket otherServer = new Socket(target.getHostName(), target.getPort());
                    logger.debug("Connected to target {}", otherServer);

                    InputStream otherIn = otherServer.getInputStream();
                    OutputStream otherOut = otherServer.getOutputStream();

                    otherOut.write(msg.getNetworkPayload());
                    logger.debug("Send message to target");

                    byte[] otherLenBytes = otherIn.readNBytes(4);
                    ByteBuffer otherBuffer = ByteBuffer.wrap(otherLenBytes);
                    int otherLen = otherBuffer.getInt();

                    byte[] otherResponse = new byte[otherLen];
                    otherIn.read(otherResponse);
                    DTMessage otherMsg = new DTInetMessage(response);
                    logger.info("Intercepted Payload Response: {}", otherMsg);

                    // write other server response back to client
                    out.write(otherMsg.getNetworkPayload());

                    in.close();
                    out.close();
                    client.close();
                }catch (IOException e){
                    throw new RuntimeException(e);
                }
            }

        }catch (IOException e){
            logger.warn("Could not connect to proxy's port");
            throw new RuntimeException(e);
        }
    }
}
