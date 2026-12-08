package org.example;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import model.ServerMessage;

import java.io.*;
import java.net.*;
import java.util.Arrays;

public class Main {
    public static void main(String[] args) throws IOException {
        args = new String[] { "0.0.0.0", "8080" };
        HttpServer server = HttpServer
                .create(new InetSocketAddress(args[0], Integer.parseInt(args[1])), 0);
        server.createContext("/", new MyHandler());
        server.setExecutor(null);
        server.start();
    }

    static class MyHandler implements HttpHandler {
        @Override
        public void handle(HttpExchange t) throws IOException {
            String response = null;
            try {
                response = sendToStudentCluster();
            } catch (ClassNotFoundException e) {
                throw new RuntimeException(e);
            }
            t.sendResponseHeaders(200, response.length());
            OutputStream os = t.getResponseBody();
            os.write(response.getBytes());
            os.close();
        }

        private String sendToStudentCluster() throws IOException, ClassNotFoundException {

            URL target = new URL("http://java-server:9000/");
            int responseCode = openConnection(target);

            System.out.println("GET Response Code :: " + responseCode);

            if (isConnected(responseCode))
                return createResponse(getResponseObject(target));

            return "Proxy: Couldn't reach student server";
        }

        private int openConnection(URL target) throws IOException {
            HttpURLConnection con = (HttpURLConnection) target.openConnection();
            return con.getResponseCode();
        }

        private boolean isConnected(int responseCode) {
            return responseCode == HttpURLConnection.HTTP_OK;
        }

        private String createResponse(byte[] responseBytes) throws IOException, ClassNotFoundException {
            if(responseBytes.length == 0) return "Got empty response from student server";
            return getServerMessage(responseBytes);
        }

        private String getServerMessage(byte[] responseBytes) throws IOException, ClassNotFoundException {
            return "Proxy Server: "+new ServerMessage(responseBytes).getProperties().toString();
        }

        private byte[] getResponseObject(URL target) throws IOException {
            ByteArrayOutputStream baos = new ByteArrayOutputStream();
            InputStream is = null;
            try {
                is = target.openStream();
                byte[] byteChunk = new byte[4096];
                int n;
                while ( (n = is.read(byteChunk)) > 0 ) {
                    baos.write(byteChunk, 0, n);
                }
            }
            catch (IOException e) {
                return new byte[0];
            }
            finally {
                if (is != null) { is.close(); }
            }
            return baos.toByteArray();
        }
    }
}