package yu.cs.capstone.v1;

import lombok.Getter;
import org.apache.logging.log4j.LogManager;

import java.math.BigInteger;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Objects;

@Getter
public class Server {

    private final InetSocketAddress address;
    private final long id;
    private final int serverHash;

    public Server(String host, int port, long id) {
        this.address = new InetSocketAddress(host, port);
        this.id = id;

        this.serverHash = HashFunction();
        LogManager.getLogger().debug("This node's hash is {}", serverHash);
    }

    private Server(InetSocketAddress address, long id) {
        this.address = address;
        this.id = id;

        this.serverHash = HashFunction();
    }

    public static Server deserialize(byte[] bytes) {
        String data = new String(bytes, StandardCharsets.UTF_8);
        String[] fields = data.split(",");
        InetSocketAddress address = new InetSocketAddress(fields[0], Integer.parseInt(fields[1]));
        long id = Long.parseLong(fields[2]);
        return new Server(address, id);
    }

    public byte[] serialize() {
        String data = address.getHostName() + "," + address.getPort() + "," + id;
        return data.getBytes(StandardCharsets.UTF_8);
    }

    /**
     * @return the port of the server
     */
    public int getPort() {
        return address.getPort();
    }

    /**
     * The function used to determine the placement of a server in the ring.
     *
     * @return the hash value of the server
     */
    private int HashFunction() {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            String serverData =  String.valueOf(id);
            byte[] hash = md.digest(serverData.getBytes(StandardCharsets.UTF_8));
            BigInteger hashInt = new BigInteger(1, hash);
            return Math.abs(hashInt.mod(BigInteger.valueOf(ServerRing.RANGE)).intValue());
        } catch (Exception e) {
            throw new RuntimeException("Error computing hash", e);
        }
    }

    @Override
    public String toString() {
        return "Node-" + id + " address:" + address;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Server server)) return false;
        return serverHash == server.serverHash;
    }

    @Override
    public int hashCode() {
        return Objects.hashCode(serverHash);
    }
}
