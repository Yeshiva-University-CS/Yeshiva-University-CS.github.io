package com.example;

import com.sun.net.httpserver.HttpServer;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpExchange;
import java.io.*;
import java.net.InetSocketAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.concurrent.TimeoutException;
import com.google.gson.JsonObject;

import com.rabbitmq.client.Connection;
import com.rabbitmq.client.Channel;
import com.rabbitmq.client.ConnectionFactory;

public class HLSServer {
     private static final String EXCHANGE_NAME = "files";
     private static HashMap<String, Double> bitrateMap = new HashMap<>();
     private static Channel channel;

    public static void main(String[] args) throws IOException {
        // Create HTTP server on port 8080
        HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);

        // Map the handler for HLS manifest
        server.createContext("/video", new HLSManifestHandler());


        //test
                Path sharedFolderPath = Paths.get("/shared-folder");

        // Check if the shared folder exists
        if (Files.exists(sharedFolderPath)) {
            // Access files in the shared folder
            try {
                // For example, read from a file
                Path filePath = sharedFolderPath.resolve("example.txt");
                String content = Files.readString(filePath);
                System.err.println("Content of example.txt: " + content);
            } catch (IOException e) {
                e.printStackTrace();
            }
        } else {
            System.err.println("Shared folder not found");
        }

        // Map the handler for segmented media files
        bitrateMap.put("480p", 1000.0);
        bitrateMap.put("720p", 2500.0);
        bitrateMap.put("1080p", 5000.0);
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost(System.getenv("RABBITMQ_HOST")); // RabbitMQ server host
        System.err.println("radskjsdfkmdsfmkldsfklmdsmkl");
        factory.setPort(Integer.parseInt(System.getenv("RABBITMQ_PORT")));
        factory.setUsername(System.getenv("RABBITMQ_USERNAME"));
        factory.setPassword(System.getenv("RABBITMQ_PASSWORD"));
        Connection connection = null;
        try {
            connection = factory.newConnection();
        } catch (IOException e) {
            // TODO Auto-generated catch block
            e.printStackTrace();
        } catch (TimeoutException e) {
            // TODO Auto-generated catch block
            e.printStackTrace();
        }
        channel = connection.createChannel();
        channel.exchangeDeclare(EXCHANGE_NAME, "fanout");
        // Start the server
        server.start();
        System.out.println("Server started on port 8080");
    }

    // Handler for serving HLS manifest
    static class HLSManifestHandler implements HttpHandler {

        @Override
        public void handle(HttpExchange exchange) throws IOException {

            // Set response headers
            exchange.getResponseHeaders().set("Content-Type", "application/vnd.apple.mpegurl");
            exchange.getResponseHeaders().set("Access-Control-Allow-Origin", "*"); // Enable CORS if needed
            System.err.println(exchange.getRequestURI().getPath());
            String fileName = exchange.getRequestURI().getPath().substring(7); // Remove '/video' from path
            String folderPath = "/shared-folder";
            File tempfile = new File(folderPath);
            tempfile.mkdirs();
            String filePath = folderPath +"/"+ fileName;
            File file = new File(filePath);
            String type = fileName.substring(fileName.length()-3);
            System.err.println("type: " + type);
            if (!file.exists()) {
                fileRequest(folderPath, fileName, type);
            }
            // Send the response
            while(!file.exists()){
                System.err.println(file.getAbsolutePath());
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException e) {
                    e.printStackTrace();
                }
            }
            // Send the response
            exchange.sendResponseHeaders(200, 0);
            OutputStream os = exchange.getResponseBody();
            os.write(readFileBytes(filePath));
            os.close();
        }

        private byte[] readFileBytes(String filePath) throws IOException {
            File file = new File(filePath);
            if (!file.exists()) {
                throw new IOException("File does not exist: " + filePath);
            }

            try (InputStream inputStream = new FileInputStream(file)) {
                return inputStream.readAllBytes();
            }
        }

        private void fileRequest(String folderpath, String fileName, String type) {
            String key = "";
            String lookAheadKey ="";
            if(type.equals(".ts")){
            String temp = fileName.substring(fileName.lastIndexOf("/")).substring(9, 12);
            int fileNum =  Integer.valueOf(temp);
            String res = fileName.split("/")[1];
            Double bitrate = bitrateMap.get(res);
            int partition = getPartitionBySegment(fileNum, bitrate);
            int nextTwoPartition = getPartitionBySegment(fileNum+2, bitrate);
            if(partition != nextTwoPartition){
                lookAheadKey = fileName.substring(0, fileName.lastIndexOf("/")) + "/" + "Partition" + nextTwoPartition + ".zip";
            }
            String videoName  = fileName.substring(0, fileName.lastIndexOf("/")) + "/" + "Partition" + partition + ".zip";
            key = videoName;
            } else {
                 key = fileName;
            }
            sendMessage(folderpath, key , type);
            if(lookAheadKey != ""){
                sendMessage(folderpath, lookAheadKey, type);
            }
        }


        public int getPartitionBySegment(int segmentNumber,double targetBitrate) {
            double segmentSizeMB = (6*targetBitrate)/(8*1024);
           // double segmentSizeMB = targetBitrate/1000000; // Convert bitrate to size in MB. // help assuming 6
            int segmentsPerPartition =  (int) Math.floor((double)25 / segmentSizeMB);
            System.err.println("seg num:" + segmentNumber);
            System.err.println("segs per:" + segmentsPerPartition);
            int partitionNumber = (segmentNumber) / segmentsPerPartition + 1;
            return partitionNumber-1;
        }
        private void sendMessage(String folderpath, String key, String type) {
            JsonObject jsonObject = new JsonObject();
            jsonObject.addProperty("folderPath", folderpath);
            jsonObject.addProperty("key", key);
            jsonObject.addProperty("type", type);
            System.err.println("jsonObject: " + jsonObject.toString());
            String message = jsonObject.toString();
            try {
                channel.basicPublish(EXCHANGE_NAME, "", null, message.getBytes());
            } catch (IOException e) {
                // TODO Auto-generated catch block
                e.printStackTrace();
            }
        }
    }
}
