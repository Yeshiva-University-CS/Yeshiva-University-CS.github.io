package edu.yu.capstone;

import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.GetResponse;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeoutException;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

import static java.lang.Thread.sleep;

public class RabbitMQReceiver {
    // Define the size of the thread pool for concurrent processing
    private static final int THREAD_POOL_SIZE = 3;


    public static void main(String[] args) {
        try{
            // Pause for 5 seconds to allow environment setup
            sleep(5_000);
        } catch(InterruptedException e){
            e.printStackTrace();
        }
        // Begin processing messages
        processMessages();
    }

    // Method to process messages received from RabbitMQ
    private static void processMessages() {
        // Create a fixed-size thread pool for concurrent processing
        ExecutorService executorService = Executors.newFixedThreadPool(THREAD_POOL_SIZE);

        // RabbitMQ connection parameters
        ConnectionFactory factory = new ConnectionFactory();
        String host = "receiver-service";
        String port = "5672";
        String username = "guest";
        String password = "REDACTED";
        String queueName = "video-upload";
        factory.setHost(host);
        factory.setPort(Integer.parseInt(port));
        factory.setUsername(username);
        factory.setPassword(password);

        try {
            // Establish connection and channel
            Connection connection = factory.newConnection();
            Channel channel = connection.createChannel();
            System.out.println(" [*] Waiting for messages. To exit press CTRL+C");

            // Declare the queue
            channel.queueDeclare(queueName, false, false, false, null);

            // Keep the program running until interrupted
            while (true) {
                // Wait for a message
                GetResponse response = channel.basicGet(queueName, false);
                if (response == null) {
                    // No message available, sleep for a while before trying again
                    sleep(1000);
                    continue;
                }

                // Convert message to string
                String file = new String(response.getBody(), StandardCharsets.UTF_8);
                System.out.println(" [x] Received '" + file + "'");

                // Convert JSON message to TranscodingTask object
                TaskJSONConversionUtility converter = new TaskJSONConverter();
                TranscodingTask task = converter.jsonTask(file);
                System.out.println(task);

                // Save the received task event
            }
        } catch (IOException | TimeoutException | InterruptedException e) {
            e.printStackTrace();
        }
    }
}
