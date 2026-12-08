package simpleclusterjar;

import java.io.IOException;
import java.io.InputStream;
import java.io.ObjectInputStream;
import java.io.OutputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.concurrent.ExecutorService;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import message.NodeMessage;
import message.impl.NodeMessageImpl;

public class ListenForTcpResponses implements Runnable {
    private final int port;
    private final ExecutorService executor;
    private final Logger logger = LogManager.getLogger(ListenForTcpResponses.class);

    public ListenForTcpResponses(int port, ExecutorService executor) {
        this.port = port;
        this.executor = executor;
    }

    @Override
    public void run() {
        try (ServerSocket serverSocket = new ServerSocket(port)) {
            while (true) {
                Socket socket = serverSocket.accept();
                logger.info("Accepted connection");
                executor.execute(new PrintTcpResponses(socket));
            }
        } catch (Exception e) {
            e.printStackTrace();
        }

    }

    class PrintTcpResponses implements Runnable {
        private final Socket socket;

        public PrintTcpResponses(Socket socket) {
            this.socket = socket;
        }

        @Override
        public void run() {
            try {
                InputStream input = socket.getInputStream();
                ObjectInputStream objInput = new ObjectInputStream(input);

                Object o = objInput.readObject();
                NodeMessage nodeMessage = (NodeMessage) o;

                System.out.println(nodeMessage);
                OutputStream output = socket.getOutputStream();
                NodeMessage response = generateNodeMessage(nodeMessage.getDestination().getHost(),
                        nodeMessage.getDestination().getPort(), nodeMessage.getSource().getHost(),
                        nodeMessage.getSource().getPort());

                logger.info("Sending response: " + response);
                output.write(response.getNetworkPayload());
                output.flush();
                logger.info("Response sent");
            } catch (Exception e) {
                e.printStackTrace();
            } finally {
                try {
                    socket.close();
                } catch (IOException e) {
                    e.printStackTrace();
                }
            }

        }

        private static NodeMessage generateNodeMessage(String sourceHost, int sourcePort, String destinationHost,
                int destinationPort) {
            return new NodeMessageImpl()
                    .addSourceHost(sourceHost)
                    .addDestinationHost(destinationHost)
                    .addSourcePort(sourcePort)
                    .addDestinationPort(destinationPort)
                    .addState(1)
                    .addMessageType(0)
                    .addPayload(("Hi " + destinationHost + " this is " + sourceHost + " tcp").getBytes());
        }
    }
}
