//import com.rabbitmq.client.Channel;
//import com.rabbitmq.client.Connection;
//import com.rabbitmq.client.ConnectionFactory;
//import com.rabbitmq.client.MessageProperties;
//import org.json.JSONObject;
//
//import java.nio.charset.StandardCharsets;
//
//import static java.lang.Thread.sleep;
//
//public class JsonTaskProducer {
//
//    private static final String TASK_QUEUE_NAME = "task_queue";
//
//    public static void main(String[] argv) throws Exception {
//        sleep(5);
//        ConnectionFactory factory = new ConnectionFactory();
//        factory.setHost("producer-service");
//        factory.setPort(5672);
//        try (Connection connection = factory.newConnection();
//             Channel channel = connection.createChannel()) {
//            channel.queueDeclare(TASK_QUEUE_NAME, true, false, false, null);
//
//            // Construct JSON task
//            JSONObject task = new JSONObject();
//            task.put("pullLocation", "s3://testing1-gadi-polster/output_directoryoutput0.mp4");
//            task.put("pushLocation", "s3://testing1-gadi-polster/");
//            task.put("bitrate", 1000000); // Set bitrate accordingly
//            task.put("mongoKey", "mongo-document-key");
//            task.put("objectKey", "video_clip_1.mp4");
//
//            // Convert JSON task to byte array
//            byte[] messageBodyBytes = task.toString().getBytes(StandardCharsets.UTF_8);
//
//            // Publish JSON task to RabbitMQ
//            channel.basicPublish("", TASK_QUEUE_NAME,
//                    MessageProperties.PERSISTENT_TEXT_PLAIN,
//                    messageBodyBytes);
//            System.out.println(" [x] Sent '" + task.toString() + "'");
//        }
//    }
//}
