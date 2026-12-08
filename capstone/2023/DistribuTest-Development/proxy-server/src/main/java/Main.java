import com.dt.proxy.server.DTProxyServer;

public class Main {

    public static void main(String[] args) {

        final int serverTcpPort = 9000;
        final int serverUdpPort = 9001;

        DTProxyServer server = new DTProxyServer(serverTcpPort, serverUdpPort);
        server.run();
    }
}
