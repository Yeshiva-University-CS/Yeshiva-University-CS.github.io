import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.MessageProperties;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

public class VideoProducer {

    private static final String QUEUE_NAME = "video_queue";

    public static void main(String[] args) throws Exception {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("localhost");

        try (Connection connection = factory.newConnection();
             Channel channel = connection.createChannel()) {

            File videoFile = new File("RabbitMQ/TestVideoRemer.mp4");
            byte[] videoBytes = Files.readAllBytes(videoFile.toPath());

            channel.queueDeclare(QUEUE_NAME, true, false, false, null);
            channel.basicPublish("", QUEUE_NAME, MessageProperties.PERSISTENT_BASIC, videoBytes);
            System.out.println(" [x] Sent video message");
        } catch (IOException e) {
            e.printStackTrace();
        }
    }
}
