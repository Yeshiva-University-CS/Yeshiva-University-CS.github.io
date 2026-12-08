package edu.yu.capstone.requeue;

import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.GetResponse;
import edu.yu.capstone.upload.RabbitMQProducer;
import edu.yu.capstone.v2metadata.TaskStatus;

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



public class RabbitMQReceiver implements Runnable{
    private RabbitMQProducer producer;
    private StatusListener listener;

    // Define the size of the thread pool for concurrent processing
    private static final int THREAD_POOL_SIZE = 3;


    public RabbitMQReceiver(RabbitMQProducer producer){
        this.producer = producer;
        this.listener = new StatusListener(producer);
    }
    @Override
    public void run() {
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
    private void processMessages() {
        // RabbitMQ connection parameters
        ConnectionFactory factory = new ConnectionFactory();
        String host = System.getenv("RABBITMQ_HOST");;
        String port = System.getenv("RABBITMQ_PORT");
        String username = System.getenv("RABBITMQ_USERNAME");
        String password = System.getenv("RABBITMQ_PASSWORD");;
        String queueName = System.getenv("RABBITMQ_LOGGER_QUEUE_NAME");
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
                UpdateTaskJSONConverter converter = new UpdateTaskJSONConverter();
                TaskUpdate task = converter.jsonTask(file);

                if (task.getStatus() == TaskStatus.FAILED){
                    this.listener.requeue(task);
                }


                //need to take the task and send an update message to the front end here
                System.out.println(task);

                // Save the received task event
            }
        } catch (IOException | TimeoutException | InterruptedException e) {
            e.printStackTrace();
        }
    }


}