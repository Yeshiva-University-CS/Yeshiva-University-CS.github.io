package edu.yu.cs.distributest.tcp;

import java.io.IOException;
import java.util.concurrent.Executors;

public class Driver {
    public static void main(String[]args) throws IOException {
        String otherHost = System.getenv("OTHER_HOST");
        int otherPort = Integer.parseInt(System.getenv("OTHER_PORT"));
        TCPProxy proxy = new TCPProxy(9090, otherHost, otherPort, Executors.newFixedThreadPool(20));
//        RawTCPProxy proxy = new RawTCPProxy(9090, otherHost, otherPort);
        proxy.listen();
    }
}
