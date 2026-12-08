package command;

import message.ProxyMessage;
import message.impl.InetAddressImpl;
import message.impl.NodeMessageImpl;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.Assert;
import org.junit.Test;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;

import static org.junit.Assert.*;

public class DTCommandDispatcherTest {

    private static final Logger logger = LogManager.getLogger(DTCommandDispatcherTest.class);

    private static final List<FilterCommand> commands = new ArrayList<>();
    private static final NodeMessageImpl nodeMsg = new NodeMessageImpl();
    private static final InetAddressImpl dest = new InetAddressImpl();
    private static final String test_payload = "test payload";

    static {
        commands.add(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0));
        commands.add(new FilterCommand(FilterAction.DROP, FilterTarget.RECEIVER,0));
        commands.add(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0));
        commands.add(new FilterCommand(FilterAction.DROP, FilterTarget.RECEIVER,0));

        dest.setHost("localhost").setPort(7001);

        nodeMsg.addSourceHost("localhost").addSourcePort(7000)
                .addDestinationHost("localhost").addDestinationPort(7001)
                .addState(CustomEnum.CUSTOM_STATE.ordinal())
                .addPayload(test_payload.getBytes());
    }

    @Test
    public void testSend() throws IOException, InterruptedException {
        Thread t1 = new Thread(getRunnable(), "server");
        t1.start();
        Thread.sleep(500);

        DTCommandDispatcher dispatcher = new DTCommandDispatcher();
        ProxyMessage proxyMessage = new ProxyMessage(nodeMsg, commands);
        dispatcher.send(proxyMessage, dest);

        Thread.sleep(2000);
        t1.join();
    }

    @Test(expected = IOException.class)
    public void testSendWithErrorCannotConnect() throws IOException {
        DTCommandDispatcher dispatcher = new DTCommandDispatcher();
        ProxyMessage proxyMessage = new ProxyMessage(nodeMsg, commands);
        dispatcher.send(proxyMessage, dest);
    }

    private ProxyMessage deserialize(byte[] bytes) throws IOException, ClassNotFoundException {
        return (ProxyMessage) new ObjectInputStream(new ByteArrayInputStream(bytes)).readObject();
    }

    private Runnable getRunnable() {
        return () -> {
            try (ServerSocket serverSocket = new ServerSocket(7001)) {
                Socket sock = serverSocket.accept();

                byte[] bytes = sock.getInputStream().readAllBytes();

                ProxyMessage proxyMessage = deserialize(bytes);

                if (proxyMessage == null) {
                    throw new NullPointerException("ProxyMessage is null");
                }

                if (proxyMessage.getMessage() == null) {
                    throw new NullPointerException("NodeMessage is null");
                }

                if (proxyMessage.getFilterCommands() == null) {
                    throw new NullPointerException("FilterCommands is null");
                }

                logger.info("Received message from DT: \n{}", proxyMessage);

                Assert.assertEquals(commands.size(), proxyMessage.getFilterCommands().size());
                Assert.assertEquals(test_payload, new String(proxyMessage.getMessage().getMessagePayload()));
            } catch (IOException | ClassNotFoundException e) {
                e.printStackTrace();
                fail(e.getMessage());
            }
        };
    }

    enum CustomEnum {
        CUSTOM_STATE;
    }
}