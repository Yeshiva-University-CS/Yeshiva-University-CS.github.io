import com.rabbitmq.client.*;

import java.io.FileWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import org.json.JSONObject;

public class JsonTaskWorker {
    private static final String TASK_QUEUE_NAME = "task_queue";

    public static void main(String[] argv) throws Exception {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("localhost");
        Connection connection = factory.newConnection();
        Channel channel = connection.createChannel();

        channel.queueDeclare(TASK_QUEUE_NAME, true, false, false, null);
        System.out.println(" [*] Waiting for messages. To exit press CTRL+C");

        channel.basicQos(1);

        DeliverCallback deliverCallback = (consumerTag, delivery) -> {
            String message = new String(delivery.getBody(), StandardCharsets.UTF_8);
            System.out.println(" [x] Received '" + message + "'");

            try {
                // Parse JSON message
                JSONObject task = new JSONObject(message);

                // Save JSON message to file
                saveJsonToFile(task);

                System.out.println(" [x] Done");
            } catch (IOException e) {
                e.printStackTrace();
            } finally {
                // Acknowledge message
                channel.basicAck(delivery.getEnvelope().getDeliveryTag(), false);
            }
        };

        channel.basicConsume(TASK_QUEUE_NAME, false, deliverCallback, consumerTag -> {
        });
    }

    private static void saveJsonToFile(JSONObject jsonObject) throws IOException {
        try (FileWriter fileWriter = new FileWriter("task.json")) {
            fileWriter.write(jsonObject.toString());
            fileWriter.flush();
        }
    }
}
