package yu.cs.capstone.v1;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ServerRingTest {

    @Test
    void testAddRemove() {
        ServerRing serverRing = new ServerRing();
        Server server = new Server("localhost",8080, 1);
        serverRing.addServer(server);
        assertEquals(serverRing.getNumServers(), 1);
        serverRing.removeServer(server);
        assertEquals(serverRing.getNumServers(), 0);
    }

    @Test
    void testServerRing() {
        ServerRing serverRing = new ServerRing();
        Server server1 = new Server("localhost",8081, 1);
        Server server2 = new Server("localhost",8082, 2);

        serverRing.addServer(server1);
        assertEquals(serverRing.getNumServers(), 1);
        List<Server> servers = serverRing.getNextKServers(1, 1);
        assertEquals(servers.size(), 1);
        assertEquals(servers.get(0), server1);

        servers = serverRing.getNextKServers(ServerRing.RANGE - 1, 1);
        assertEquals(servers.size(), 1);
        assertEquals(servers.get(0), server1);

        serverRing.addServer(server2);
        assertEquals(serverRing.getNumServers(), 2);
        servers = serverRing.getNextKServers(1, 2);
        assertEquals(servers.size(), 2);
        assertTrue(servers.get(0).equals(server1) && servers.get(1).equals(server2) ||
                servers.get(0).equals(server2) && servers.get(1).equals(server1));
    }

}