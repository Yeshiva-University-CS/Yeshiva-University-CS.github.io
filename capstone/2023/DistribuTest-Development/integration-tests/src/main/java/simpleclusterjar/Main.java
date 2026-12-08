package simpleclusterjar;

import java.util.Arrays;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import message.NodeMessage;
import message.impl.NodeMessageImpl;

public class Main {

    private static final int nodeTcpPort = 9002;
    private static final int nodeUdpPort = 9003;
    private static String nodeName;

    public static void main(String[] args) throws InterruptedException {
        nodeName = args[0];

        System.out.println("Node name: " + nodeName);

        List<String> nodes = Arrays.asList(args).subList(1, args.length);
        System.out.println("Peer nodes: " + nodes);

        Thread.sleep(10000);

        ExecutorService executor = Executors.newFixedThreadPool(12);

        // ListenForTcpResponses tcpListener = new ListenForTcpResponses(nodeTcpPort, executor);
        // executor.execute(tcpListener);
        ListenForUdpResponses udpListener = new ListenForUdpResponses(nodeUdpPort, executor);
        executor.execute(udpListener);

        for (String node : nodes) {
            // executor.execute(new SendTcpMessages(generateTCPNodeMessage(nodeName, nodeTcpPort, node, nodeTcpPort)));
            executor.execute(new SendUdpMessages(generateUdpNodeMessage(nodeName, nodeUdpPort, node, nodeUdpPort)));
        }

    }

    private static NodeMessage generateTCPNodeMessage(String sourceHost, int sourcePort, String destinationHost,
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

    private static NodeMessage generateUdpNodeMessage(String sourceHost, int sourcePort, String destinationHost,
            int destinationPort) {
        return new NodeMessageImpl()
                .addSourceHost(sourceHost)
                .addDestinationHost(destinationHost)
                .addSourcePort(sourcePort)
                .addDestinationPort(destinationPort)
                .addState(1)
                .addPayload(("Hi " + destinationHost + " this is " + sourceHost + " udp").getBytes());
    }

}
