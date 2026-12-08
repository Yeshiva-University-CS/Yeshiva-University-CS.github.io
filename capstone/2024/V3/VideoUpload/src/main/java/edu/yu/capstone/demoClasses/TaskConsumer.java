package edu.yu.capstone.demoClasses;

import com.rabbitmq.client.*;

import java.io.IOException;

import edu.yu.capstone.v2metadata.Task;

public class TaskConsumer {
    private static final String TASK_QUEUE_NAME = "video-upload";

    public static void main(String[] argv) throws Exception {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("producer-service");
        factory.setPort(5672);
        Connection connection = factory.newConnection();
        Channel channel = connection.createChannel();

        channel.queueDeclare(TASK_QUEUE_NAME, true, false, false, null);
        System.out.println(" [*] Waiting for messages. To exit press CTRL+C");

        channel.basicQos(1);

        DeliverCallback deliverCallback = (consumerTag, delivery) -> {
            try {

//                // Parse JSON message
//                String message = new String(delivery.getBody(), StandardCharsets.UTF_8);
//                TaskJSONConversionUtility converter= new TaskJSONConverter();
//                TranscodingTask task = converter.jsonTask(message);
//                // Retrieve the parameters from JSON object
//                String bucketPullname = task.getBucketPull();
//                String bucketPushname = task.getBucketPush();
//                String resolution = task.getResolution();
//                String uploadName = task.getUploadName();
//                Map<String, String> segmentDetails = task.getMap();
//                JSONObject taskJson = new JSONObject(message);

//              (int targetBitrate, int jobId, int taskId, TaskStatus status, Map<String, String> segmentsToPartition,
//                        String sourceBucket, String targetBucket, String targetObjectKey)
                // Create Task object
//                Task task = new Task(jobId, taskId, status, segmentsToPartition,"",targetBitrate,"");

                // Process the task (e.g., perform encoding)
//                processTask(task);

                // Acknowledge message
                channel.basicAck(delivery.getEnvelope().getDeliveryTag(), false);
                System.out.println(" [x] Done");
            } catch (IOException e) {
                e.printStackTrace();
            }
        };

        channel.basicConsume(TASK_QUEUE_NAME, false, deliverCallback, consumerTag -> {
        });
    }

    // Method to simulate processing of the task
    private static void processTask(Task task) {
        // Placeholder for actual processing logic
        System.out.println("Processing task: " + task);
    }
}
