package simpleclusterjar;

import java.io.ObjectInputStream;
import java.net.Socket;

import message.NodeMessage;

public class SendTcpMessages implements Runnable {
    private final NodeMessage message;

    public SendTcpMessages(NodeMessage message) {
        this.message = message;
    }

    @Override
    public void run() {
        System.out.println("Sending message: " + this.message);
        try (Socket socket = new Socket(message.getDestination().getHost().toString(),
                message.getDestination().getPort())) {
            socket.getOutputStream().write(this.message.getNetworkPayload());
            ObjectInputStream obj = new ObjectInputStream(socket.getInputStream());
            NodeMessage response = (NodeMessage) obj.readObject();
            System.out.println("Received response: " + response);
            
            //TODO make sure that close gets transmitted over proxy
            socket.close();
        } catch (Exception e) {
            System.out.println("Error sending message: " + this.message);
            e.printStackTrace();
        }
    }
}
