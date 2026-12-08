package com.file;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.jar.JarEntry;
import java.util.jar.JarFile;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.nio.file.Path;
import java.nio.file.Paths;

import com.amazonaws.auth.AWSStaticCredentialsProvider;
import com.amazonaws.auth.BasicAWSCredentials;
import com.amazonaws.client.builder.AwsClientBuilder;
import com.amazonaws.services.s3.AmazonS3;
import com.amazonaws.services.s3.AmazonS3ClientBuilder;
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.DeliverCallback;

public class FileDownloader {
        private static final String EXCHANGE_NAME = "files";
        final static String ENDPOINT = System.getenv("AWS_ENDPOINT");
        private static HashMap<String, Double> bitrateMap = new HashMap<>();
        private static final String bucket = "transcoded-video-bucket-1";
     private static void fetchFromS3(String folderpath, String key, String type) {
            AmazonS3 s3Client = AmazonS3ClientBuilder.standard()
            .withCredentials(new AWSStaticCredentialsProvider(new BasicAWSCredentials("", "")))
            .withEndpointConfiguration(new AwsClientBuilder.EndpointConfiguration(ENDPOINT, ""))
            .build();
            String nkey = key.replaceAll("/", "-");
            System.err.println("key: " + key);
            System.err.println("type: " + type);
            System.err.println("folderpath: " + folderpath);
            File file = new File(folderpath + "/"+key.substring(0, key.lastIndexOf("/")));
            file.mkdirs();
            var o = s3Client.getObject(bucket, nkey);
             try {
                if(type.equals(".ts")){
                o.getObjectContent().transferTo(new FileOutputStream(folderpath + "/"+ key));
                } else {
                    o.getObjectContent().transferTo(new FileOutputStream(folderpath+"/"+key));
                    System.err.println(folderpath+"/"+key);
                }
             } catch (Exception e) {
                // TODO Auto-generated catch block
                 e.printStackTrace();
             }
             if(type.equals(".ts")){
                unzip(folderpath+"/"+key, file.getPath());
             }else{
               // new S3reretriever(folderpath, filePath).run();
             }
            }
            private static void unzip(String zipFilePath, String destDirectory) {
                    File destDir = new File(destDirectory);
                    if (!destDir.exists()) {
                        destDir.mkdir();
                    }

                    try (ZipInputStream zipIn = new ZipInputStream(new FileInputStream(zipFilePath))) {
                        ZipEntry entry = zipIn.getNextEntry();
                        while (entry != null) {
                            String filePath = destDirectory + File.separator + entry.getName();
                            if (!entry.isDirectory()) {
                                extractFile(zipIn, filePath);
                            } else {
                                File dir = new File(filePath);
                                dir.mkdir();
                            }
                            zipIn.closeEntry();
                            entry = zipIn.getNextEntry();
                        }
                    } catch (IOException e) {
                        e.printStackTrace();
                    }
                }
                private static void extractFile(ZipInputStream zipIn, String filePath) throws IOException {
                    try (FileOutputStream fos = new FileOutputStream(filePath)) {
                        byte[] buffer = new byte[1024];
                        int bytesRead;
                        while ((bytesRead = zipIn.read(buffer)) != -1) {
                            fos.write(buffer, 0, bytesRead);
                        }
                    }
                }

    public static void main(String[] args) throws Exception{
            // test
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
                // Start the server
        // Establishing connection to RabbitMQ server
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost(System.getenv("RABBITMQ_HOST")); // RabbitMQ server host
        System.err.println("radskjsdfkmdsfmkldsfklmdsmkl");
        factory.setPort(Integer.parseInt(System.getenv("RABBITMQ_PORT")));
        factory.setUsername(System.getenv("RABBITMQ_USERNAME"));
        factory.setPassword(System.getenv("RABBITMQ_PASSWORD"));
        Connection connection = factory.newConnection();
        Channel channel = connection.createChannel();
            // Declaring the queue

            channel.exchangeDeclare(EXCHANGE_NAME, "fanout");
            String queueName = channel.queueDeclare().getQueue();
            channel.queueBind(queueName, EXCHANGE_NAME, "");
            System.out.println(" [*] Waiting for messages. To exit press CTRL+C");

            // Creating a consumer
            DeliverCallback deliverCallback = (consumerTag, delivery) -> {
                String message = new String(delivery.getBody(), "UTF-8");
                System.out.println(" [x] Received '" + message + "'");
                Gson gson = new Gson();
                JsonObject jsonObject = gson.fromJson(message, JsonObject.class);

                fetchFromS3(jsonObject.get("folderPath").getAsString(), jsonObject.get("key").getAsString(), jsonObject.get("type").getAsString());
            };

            channel.basicConsume(queueName, true, deliverCallback, consumerTag -> { });
        }
}
