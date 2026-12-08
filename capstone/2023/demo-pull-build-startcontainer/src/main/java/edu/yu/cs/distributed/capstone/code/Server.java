package edu.yu.cs.distributed.capstone.code;

import java.io.IOException;
import java.net.InetSocketAddress;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;

public class Server {
    public static void main(String[] args) throws NumberFormatException, IOException {
        args = new String[] { "0.0.0.0", "8080" };
        HttpServer server = HttpServer
                .create(new InetSocketAddress(args[0], Integer.parseInt(args[1])), 0);
        server.createContext("/ping", new MyHandler());
        server.setExecutor(null); // creates a default executor
        server.start();
    }

    static class MyHandler implements HttpHandler {
        @Override
        public void handle(HttpExchange t) throws IOException {
            String response = "ping";
            t.sendResponseHeaders(200, response.length());
            t.getResponseBody().write(response.getBytes());
            t.getResponseBody().close();
        }
    }
}
