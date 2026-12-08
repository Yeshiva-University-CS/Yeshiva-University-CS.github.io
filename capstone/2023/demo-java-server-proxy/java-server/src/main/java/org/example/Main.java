package org.example;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import model.Message;
import model.ServerMessage;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.util.Map;

public class Main {
    public static void main(String[] args) throws IOException, ClassNotFoundException {
        args = new String[] { "0.0.0.0", "9000" };
        HttpServer server = HttpServer
                .create(new InetSocketAddress(args[0], Integer.parseInt(args[1])), 0);
        server.createContext("/", new MyHandler());
        server.setExecutor(null);
        server.start();
    }

    static class MyHandler implements HttpHandler {
        @Override
        public void handle(HttpExchange t) throws IOException {

            Message responseMsg = new ServerMessage(Map.ofEntries(
                    Map.entry("ROLE", "FOLLOWER"),
                    Map.entry("ADDR", "java-server:9000")
            ));

            byte[] responseBytes = responseMsg.getPayload();

            t.sendResponseHeaders(200, responseBytes.length);

            OutputStream os = t.getResponseBody();
            os.write(responseBytes);
            os.close();
        }
    }
}