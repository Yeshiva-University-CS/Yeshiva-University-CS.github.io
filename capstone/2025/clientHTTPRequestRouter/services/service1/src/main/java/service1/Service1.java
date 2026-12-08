package service1;
import com.rabbitmq.client.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeoutException;


public class Service1 {
    private static final String QUEUE_NAME = "service1";
    private static final String RABBITMQ_HOST = "localhost";
    //private static final String RABBITMQ_HOST = "rabbitmq";  // Docker service name


    public static void main(String[] args) throws IOException, TimeoutException {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost(RABBITMQ_HOST);

        Connection connection = factory.newConnection();
        Channel channel = connection.createChannel();
        channel.queueDeclare(QUEUE_NAME, true, false, false, null);
        System.out.println(" [*] Waiting for messages in " + QUEUE_NAME);

        DeliverCallback deliverCallback = (consumerTag, delivery) -> {
            String message = new String(delivery.getBody(), StandardCharsets.UTF_8);
            System.out.println(" [x] Received '" + message + "'");

            String correlationId = delivery.getProperties().getCorrelationId();
            String replyTo = delivery.getProperties().getReplyTo();
            String response = "{\"message\": \"Response from Service1!\"}\n";

            // Create reply properties
            AMQP.BasicProperties replyProps = new AMQP.BasicProperties.Builder()
                    .correlationId(correlationId)
                    .build();

            // Send the reply to the replyTo queue
            channel.basicPublish("", replyTo, replyProps, response.getBytes(StandardCharsets.UTF_8));
            System.out.println(" [✔] Replied with: " + response);
        };

        channel.basicConsume(QUEUE_NAME, true, deliverCallback, consumerTag -> {});
    }
}
