import message.NodeMessage;
import message.ProxyMessage;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.*;
import java.net.*;

class GatewayServer{

    private static final Logger logger = LogManager.getLogger(GatewayServer.class);
    private final int port;
    private final int secondIntervals;
    private final int maxRetries;

    GatewayServer(int port, int secondIntervals, int maxRetries) {
        this.port = port;
        this.secondIntervals = secondIntervals;
        this.maxRetries = maxRetries;
    }


    public void start(){
        logger.info("Starting GatewayServer");
        try (ServerSocket serverSocket = new ServerSocket(port)) {
            while (true) {
                Socket socket = serverSocket.accept();

                ProxyMessage incomingDTMessage = (ProxyMessage) deserialize(socket.getInputStream());

                logger.info("Received message from DT {}", incomingDTMessage);

                // since we created a node message to contain the proxy address,
                // we need to extract it and send a null node message (DT Messages NodeMessage is null)
                NodeMessage messageWithDstAddress = incomingDTMessage.getMessage();

                InetSocketAddress proxyDestination  = new InetSocketAddress(
                        messageWithDstAddress.getDestination().getHost(),
                        messageWithDstAddress.getDestination().getPort());

                ProxyMessage outgoingProxyMessage = new ProxyMessage(null, incomingDTMessage.getFilterCommands());

                boolean sent = false;
                int currentRetries = 0;
                int waitTime = this.secondIntervals * 1000;
                IOException exception = null;

                while(!sent && (currentRetries < this.maxRetries)) {
                    try (Socket proxySocket = new Socket(proxyDestination.getAddress(), proxyDestination.getPort())) {
                        logger.info("Connected to proxy {}", proxyDestination);

                        proxySocket.getOutputStream().write(serialize(outgoingProxyMessage));
                        proxySocket.getOutputStream().flush();

                        logger.info("Sent filters message to {}", proxyDestination);
                        sent = true;
                    }catch (IOException e){
                        exception = e;
                        currentRetries++;
                        logger.error("Failed to send message to proxy {}", proxyDestination);
                        logger.error("Retry {}/{} in {} seconds", currentRetries, this.maxRetries, this.secondIntervals);
                        Thread.sleep(waitTime);
                    }
                }

                if(!sent && exception != null){
                    logger.error("Failed to send message to proxy");
                    exception.printStackTrace();
                }

                socket.close();
            }
        } catch (IOException | ClassNotFoundException | InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    private Object deserialize(InputStream inputStream) throws IOException, ClassNotFoundException {
        return new ObjectInputStream(inputStream).readObject();
    }

    private byte[] serialize(ProxyMessage proxyMessage) throws IOException {
        ByteArrayOutputStream byteOut = new ByteArrayOutputStream();
        ObjectOutputStream objOut = new ObjectOutputStream(byteOut);
        objOut.writeObject(proxyMessage);
        objOut.flush();
        byte[] bytes = byteOut.toByteArray();
        objOut.close();
        byteOut.close();
        return bytes;
    }

}