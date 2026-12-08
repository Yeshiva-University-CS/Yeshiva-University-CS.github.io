package simpleclusterjar;

import java.io.ByteArrayInputStream;
import java.io.ObjectInputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.util.concurrent.ExecutorService;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import message.NodeMessage;

public class ListenForUdpResponses implements Runnable {
    private final int port;
    private final Logger logger = LogManager.getLogger(ListenForUdpResponses.class);

    public ListenForUdpResponses(int port, ExecutorService executor) {
        this.port = port;
    }

    @Override
    public void run() {
        try {
            try (DatagramSocket socket = new DatagramSocket(port)) {

                while (true) {
                    DatagramPacket packet = datagramPacket();
                    logger.info("Waiting for UDP message on: {}", port);
                    socket.receive(packet);
                    logger.info("Received UDP message");
                    ObjectInputStream objInput = new ObjectInputStream(new ByteArrayInputStream(packet.getData()));
                    Object o = objInput.readObject();
                    NodeMessage nodeMessage = (NodeMessage) o;
                    System.out.println(nodeMessage);
                }
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
    }

    private static DatagramPacket datagramPacket() {
        return new DatagramPacket(new byte[MAX_DATAGRAM_LENGTH], MAX_DATAGRAM_LENGTH);
    }

    private static final int MAX_DATAGRAM_LENGTH = 4096;

}
