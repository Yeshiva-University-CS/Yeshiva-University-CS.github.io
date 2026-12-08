package edu.yu.cs.distributed.capstone.proxy;

import edu.yu.cs.distributed.capstone.proxy.connection.ConnectionManager;
import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationPrinter;
import edu.yu.cs.distributed.capstone.proxy.filter.Filter;

import edu.yu.cs.distributed.capstone.proxy.zookeeper.ZookeeperNotificationPrinter;

import edu.yu.cs.distributed.capstone.proxy.tcp.filter.TCPFilter;
import edu.yu.cs.distributed.capstone.proxy.tcp.connection.TCPConnectionManager;
import edu.yu.cs.distributed.capstone.proxy.tcp.TCPProxy;

import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class ProxyDriver {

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

    public static void main(String[] args){

        new Thread(()->{
            System.out.println("Starting Leader Election Proxy -->{"+LE_SERVER_HOST+":"+LE_SERVER_PORT+"}-->{"+ZOO_SERVER_HOST+":"+ZOO_LE_SERVER_PORT+"}");
            Executor executor = Executors.newFixedThreadPool(5);
            ConnectionManager connectionManager = new TCPConnectionManager(executor);
            Filter filter = new TCPFilter();
            NotificationPrinter printer = new ZookeeperNotificationPrinter();

            Proxy proxy = new TCPProxy(
                    Integer.parseInt(LE_SERVER_PORT),
                    ZOO_SERVER_HOST,
                    Integer.parseInt(ZOO_LE_SERVER_PORT),
                    connectionManager,
                    printer,
                    filter);

            proxy.listen();

        }).start();

        new Thread(()->{
            System.out.println("Starting Peer Server Proxy -->{"+PS_SERVER_HOST+":"+PS_SERVER_PORT+"}-->{"+ZOO_SERVER_HOST+":"+ZOO_PS_SERVER_PORT+"}");
            Executor executor = Executors.newFixedThreadPool(5);
            NotificationPrinter printer = new ZookeeperNotificationPrinter();
            Filter filter = new TCPFilter();
            ConnectionManager connectionManager = new TCPConnectionManager(executor);

            Proxy proxy = new TCPProxy(
                    Integer.parseInt(PS_SERVER_PORT),
                    ZOO_SERVER_HOST,
                    Integer.parseInt(ZOO_PS_SERVER_PORT),
                    connectionManager,
                    printer,
                    filter);

            proxy.listen();

        }).start();

        while(true);
    }
}
