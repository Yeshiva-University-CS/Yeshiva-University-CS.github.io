import command.FilterAction;
import command.FilterCommand;
import command.FilterTarget;
import message.NodeMessage;
import message.ProxyMessage;
import message.impl.NodeMessageImpl;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.Ignore;
import org.junit.Test;

import java.io.*;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.List;

public class GatewayServerTest {

    @Ignore
    @Test
    public void gatewayTest() {
        int gatewayPort = 9090;
        int nodePort = 9091;

        Thread thread1 = new Thread(()->{
            GatewayServer gatewayServer = new GatewayServer(gatewayPort, 5, 5);
            gatewayServer.start();
        });
        thread1.setName("Gateway-Server-1");

        Thread thread2 = new Thread(()->{
            NodeServer nodeServer = new NodeServer(nodePort);
            try {
                nodeServer.start();
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
        });
        thread2.setName("Node-Server-2");

        thread1.start();
//        thread2.start();

        try{
            Thread.sleep(10000);
        } catch (InterruptedException e) {
            e.printStackTrace();
        }

        // This is what DT client is supplying
        List<FilterCommand> killSelf = List.of(new FilterCommand(FilterAction.FREEZE, FilterTarget.SELF,0));
        ProxyMessage testMessage = new ProxyMessage(null, killSelf);

        // this will automatically be created by the CommandDispatcher when they call dispatcher.send(message, node-addr)
        NodeMessage nodeMessage = new NodeMessageImpl()
                .addDestinationHost("localhost")
                .addDestinationPort(nodePort);

        ProxyMessage gatewayMessage = new ProxyMessage(nodeMessage, testMessage.getFilterCommands());

        // this is how DT send messages to the gateway
        try(Socket dtSocket = new Socket("localhost", gatewayPort)) {
            dtSocket.getOutputStream().write(serialize(gatewayMessage));
            dtSocket.getOutputStream().flush();
        } catch (Exception e) {
            e.printStackTrace();
        }

        try {
            thread1.join();
            thread2.join();
        } catch (InterruptedException e) {
            e.printStackTrace();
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

    class NodeServer{

        private static final Logger logger = LogManager.getLogger(NodeServer.class);
        private final int port;

        NodeServer(int port) {
            this.port = port;
        }
        public void start() throws InterruptedException {
            Thread.sleep(10_000);
            logger.info("Starting NodeServer");
            try (ServerSocket serverSocket = new ServerSocket(port)) {
                while (true) {
                    Socket socket = serverSocket.accept();
                    ProxyMessage incomingDTMessage = (ProxyMessage) deserialize(socket.getInputStream());
                    logger.info("Received message from Gateway {}", incomingDTMessage);
                    socket.close();
                }
            } catch (IOException | ClassNotFoundException e) {
                throw new RuntimeException(e);
            }
        }
    }
}
