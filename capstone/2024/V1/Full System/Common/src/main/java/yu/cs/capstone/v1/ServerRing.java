package yu.cs.capstone.v1;

import java.util.ArrayList;
import java.util.List;
import java.util.TreeMap;

public class ServerRing {

    public static final int RANGE = 1000000; // number of possible hash values

    /**
     * Number of virtual nodes used to represent each server in the ring.
     */
//    private final int numVirtualNodes;
    private final TreeMap<Integer, Server> ring = new TreeMap<>();
//    private final HashMap<Server, Set<Integer>> serverHashes = new HashMap<>(); // this is for virtual nodes


    //TODO: implement virtual Nodes commented out code is for virtual nodes
//    private ServerRing(int numVirtualNodes) {
//        if (numVirtualNodes <= 0) {
//            throw new IllegalArgumentException("Number of virtual nodes must be greater than 0");
//        }
//        this.numVirtualNodes = numVirtualNodes;
//    }
//
//    public ServerRing() {
//        this(1);
//    }

    public synchronized void addServer(Server s) {
        ring.put(s.getServerHash(), s);
//        Set<Integer> hashes = new HashSet<>();
//        for (int i = 0; i < numVirtualNodes; i++) {
//            int hash = s.getServerHash();
//            ring.put(hash, s);
//            hashes.add(hash);
//        }
//        serverHashes.put(s, hashes);
    }

    public synchronized void removeServer(Server s) {
        ring.remove(s.getServerHash());
//        for (int hash : serverHashes.get(s)) {
//            ring.remove(hash);
//        }
//        serverHashes.remove(s);
    }

    /**
     * Get the next k servers in the ring starting from the given hash.
     *
     * @param hash the hash value to start from
     * @param k the number of servers to get
     * @return the next k servers after the given hash
     */
    public synchronized List<Server> getNextKServers(int hash, int k) {
        if (k <= 0) {
            throw new IllegalArgumentException("k must be greater than 0");
        }
        if (k > ring.size()) {
            throw new IllegalArgumentException("k must be less than or equal to the number of servers in the ring");
        }
        if (hash < 0 || hash >= RANGE) {
            throw new IllegalArgumentException("hash must be between 0 and " + RANGE);
        }

        // get the first server whose hash is greater than or equal to the given hash
        var entry = ring.ceilingEntry(hash);

        // if no such server exists, loop back to the first server in the ring
        if (entry == null) {
            entry = ring.firstEntry();
        }

        List<Server> servers = new ArrayList<>();

        servers.add(entry.getValue());

        // get the next k-1 servers
        for (int i = 1; i < k; i++) {
            // get the next server in the ring looping back to the first server if we reach the end
            if ((entry = ring.higherEntry(entry.getKey())) == null) {
                entry = ring.firstEntry();
            }
            servers.add(entry.getValue());
        }

        return servers;
    }

    public synchronized Server getServer(int hash) {
        if (hash < 0 || hash >= RANGE) {
            throw new IllegalArgumentException("hash must be between 0 and " + RANGE);
        }
        var entry = ring.ceilingEntry(hash);
        if (entry == null) {
            entry = ring.firstEntry();
        }
        return entry.getValue();
    }

    public synchronized Server getServerAfter(Server s) {
        int hash = s.getServerHash();
        var entry = ring.higherEntry(hash);
        if (entry == null) {
            entry = ring.firstEntry();
        }
        return entry.getValue();
    }

    public synchronized int getNumServers() {
        return ring.size();
    }
}
