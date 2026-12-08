package edu.yu.cs.distributed.capstone.proxy;

import java.util.List;
import java.util.ArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;

public class Server {

    /* zookeeper node server host */
    final static String ZOO_SERVER_HOST = System.getenv("ZOO_SERVER_HOST");

    /* zookeeper node leader election port */
    final static String ZOO_LE_SERVER_PORT = System.getenv("ZOO_LE_SERVER_PORT");

    /* zookeeper node peer server port */
    final static String ZOO_PS_SERVER_PORT = System.getenv("ZOO_PS_SERVER_PORT");

    /* zookeeper node client port */
    final static String ZOO_CLIENT_PORT = System.getenv("ZOO_CLIENT_PORT");

    /* proxy server leader election */
    final static String LE_SERVER_PORT = System.getenv("LE_SERVER_PORT");
    final static String LE_SERVER_HOST = System.getenv("LE_SERVER_HOST");

    /* proxy server peer server */
    final static String PS_SERVER_PORT = System.getenv("PS_SERVER_PORT");
    final static String PS_SERVER_HOST = System.getenv("PS_SERVER_HOST");

    public static void main(String[] args) throws NumberFormatException{
        // Zookeeper runs two servers
        //  1. Leader election messages
        //  2. Other communication ex. Heartbeats
        // so we create two proxy servers for these servers
        try(ExecutorService executor = Executors.newFixedThreadPool(2)) {

            List<ProxyServer> servers = new ArrayList<>();

            /*
                ProxyServer(    proxy server name,
                                proxy server host,
                                proxy server port,
                                zookeeper node host,
                                zookeeper node port
                           )
             */

            servers.add(new ProxyServer(
                    "LeaderElectionServer: ",
                    LE_SERVER_HOST,
                    Integer.parseInt(LE_SERVER_PORT),
                    ZOO_SERVER_HOST,
                    Integer.parseInt(ZOO_LE_SERVER_PORT)));

            servers.add(new ProxyServer(
                    "PeerServer: ",
                    PS_SERVER_HOST,
                    Integer.parseInt(PS_SERVER_PORT),
                    ZOO_SERVER_HOST,
                    Integer.parseInt(ZOO_PS_SERVER_PORT)));

            servers.forEach(executor::execute);
            while (true) ;
        }
    }
}
