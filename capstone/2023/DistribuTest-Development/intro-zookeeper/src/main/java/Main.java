import edu.yu.cs.com3800.stage5.GatewayServer;
import edu.yu.cs.com3800.stage5.ZooKeeperPeerServerImpl;

import java.io.BufferedReader;
import java.io.FileReader;
import java.net.InetSocketAddress;
import java.util.*;

public class Main {

    public static void main(String[] args) {
        int httpPort;
        int myPort;
        long peerEpoch;
        long myId;
        Map<Long, InetSocketAddress> peers = new HashMap<>();
        Set<Long> observers = new HashSet<>();

        String configFilePath = args[0];

        try (BufferedReader reader = new BufferedReader(new FileReader(configFilePath))) {
            Map<String, String> config = new HashMap<>();
            String line;
            while ((line = reader.readLine()) != null) {
                line = line.trim();
                if (line.startsWith("#") || line.isEmpty()) {
                    continue;
                }
                String[] parts = line.split("=");
                if (parts.length != 2) {
                    continue;
                }
                config.put(parts[0].trim(), parts[1].trim());
            }
            myPort = Integer.parseInt(config.getOrDefault("port", ""));
            peerEpoch = Long.parseLong(config.getOrDefault("peerEpoch", "0"));
            myId = Long.parseLong(config.getOrDefault("serverId", ""));
            httpPort = Integer.parseInt(config.getOrDefault("httpPort", "8080"));
            for (String peer : config.getOrDefault("peers", "").split(";")) {
                String[] peerParts = peer.split(",");
                if (peerParts.length != 2) {
                    continue;
                }
                long peerId = Long.parseLong(peerParts[0].trim());
                String[] addressParts = peerParts[1].split(":");
                if (addressParts.length != 2) {
                    continue;
                }
                String host = addressParts[0].trim();
                int portNumber = Integer.parseInt(addressParts[1].trim());
                peers.put(peerId, new InetSocketAddress(host, portNumber));
            }

            for (String peer : config.getOrDefault("observers", "").split(";")) {
                String[] peerParts = peer.split(",");
                if (peerParts.length != 2) {
                    continue;
                }
                long peerId = Long.parseLong(peerParts[0].trim());
                String[] addressParts = peerParts[1].split(":");
                if (addressParts.length != 2) {
                    continue;
                }
                String host = addressParts[0].trim();
                int portNumber = Integer.parseInt(addressParts[1].trim());
                peers.put(peerId, new InetSocketAddress(host, portNumber));
                observers.add(peerId);
            }
            if (observers.contains(myId)) {
                GatewayServer gatewayServer = new GatewayServer(httpPort, myPort, peerEpoch, myId, peers, observers.size());
                System.out.println("Starting GatewayServer on port " + httpPort);
                gatewayServer.start();
            }
            else {
                ZooKeeperPeerServerImpl zooKeeperPeerServer = new ZooKeeperPeerServerImpl(myPort, peerEpoch, myId, peers, observers);
                System.out.println("Starting ZooKeeperPeerServer on port " + myPort);
                zooKeeperPeerServer.start();
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
    }
}
