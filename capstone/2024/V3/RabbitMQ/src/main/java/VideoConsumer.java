import com.rabbitmq.client.*;

import java.io.FileOutputStream;
import java.io.IOException;

public class VideoConsumer {

    private static final String QUEUE_NAME = "video_queue";

    public static void main(String[] args) throws Exception {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("localhost");
        Connection connection = factory.newConnection();
        Channel channel = connection.createChannel();

        channel.queueDeclare(QUEUE_NAME, true, false, false, null);
        System.out.println(Thread.currentThread().getName() + " [*] Waiting for video messages. To exit press CTRL+C");

        channel.basicQos(1);

        DeliverCallback deliverCallback = (consumerTag, delivery) -> {
            byte[] videoBytes = delivery.getBody();
            saveVideoToFile(videoBytes, "received_video.mp4");

            System.out.println(" [x] Received video message");
            channel.basicAck(delivery.getEnvelope().getDeliveryTag(), false);
        };
        channel.basicConsume(QUEUE_NAME, false, deliverCallback, consumerTag -> {
        });
    }

    private static void saveVideoToFile(byte[] videoBytes, String fileName) {
        try (FileOutputStream fos = new FileOutputStream(fileName)) {
            fos.write(videoBytes);
            System.out.println("Video saved to file: " + fileName);
        } catch (IOException e) {
            e.printStackTrace();
        }
    }
}
