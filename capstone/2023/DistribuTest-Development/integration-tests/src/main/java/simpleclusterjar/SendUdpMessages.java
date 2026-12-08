package simpleclusterjar;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetSocketAddress;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import message.NodeMessage;

public class SendUdpMessages implements Runnable {

    private final NodeMessage message;
    private final Logger logger = LogManager.getLogger(SendUdpMessages.class);

    public SendUdpMessages(NodeMessage message) {
        this.message = message;
    }

    @Override
    public void run() {
        try (DatagramSocket socket = new DatagramSocket()) {
            socket.setReuseAddress(true);
            socket.connect(
                    new InetSocketAddress(message.getDestination().getHost(), message.getDestination().getPort()));
            DatagramPacket packet = new DatagramPacket(message.getNetworkPayload(), message.getNetworkPayload().length);
            logger.info("Sending UDP message: " + this.message);
            socket.send(packet);
        } catch (Exception e) {
            System.out.println("Error sending message: " + this.message);
            e.printStackTrace();
        }
    }

}
