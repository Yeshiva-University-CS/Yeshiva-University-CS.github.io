package command;


import message.NodeMessage;
import message.ProxyMessage;
import message.address.Address;

import message.impl.NodeMessageImpl;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.ObjectOutputStream;
import java.net.Socket;

public class DTCommandDispatcher implements CommandDispatcher {

    private static final Logger logger = LogManager.getLogger(DTCommandDispatcher.class);
    // TODO set and get as env variables?
    private final String DT_GATEWAY_HOST = System.getProperty("GATEWAY_HOST");
    private final int DT_GATEWAY_PORT = Integer.parseInt(System.getProperty("GATEWAY_PORT"));




    @Override
    public void send(ProxyMessage message, Address address) throws IOException {

        // create a node message with the destination of the proxy the message is for
        // when it arrives at the gateway it will remove this node message, so it knows it came from DT
        NodeMessage nodeMessage = new NodeMessageImpl()
                .addDestinationHost(address.getHost())
                .addDestinationPort(address.getPort());

        // create the new proxy message
        ProxyMessage gatewayMessage = new ProxyMessage(nodeMessage, message.getFilterCommands());

        try(Socket socket = new Socket(DT_GATEWAY_HOST, DT_GATEWAY_PORT)) {
            socket.getOutputStream().write(serialize(gatewayMessage));
            socket.getOutputStream().flush();
            logger.info("Sent message {} to proxy {}", message, address);
        } catch (IOException e) {
            logger.error("Failed to send message {} to address {}", message, address);
            throw e;
        }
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
