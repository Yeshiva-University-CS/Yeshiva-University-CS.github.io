package edu.yu.capstone.upload;

import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.MessageProperties;
import edu.yu.capstone.v2metadata.TaskJSONConverter;
import edu.yu.capstone.v2metadata.TranscodingTask;

import java.io.IOException;
import java.util.concurrent.TimeoutException;

import static java.lang.Thread.sleep;

public class RabbitMQProducer {

    private final String TASK_QUEUE_NAME;
//    private String host = "receiver-service";
    private String host = System.getenv("RABBITMQ_HOST");;

    private String port = System.getenv("RABBITMQ_PORT");
    private ConnectionFactory factory;
    private Channel channel;

    public RabbitMQProducer(String taskQueue){
        this.TASK_QUEUE_NAME = taskQueue;
        this.factory = new ConnectionFactory();
        String username = System.getenv("RABBITMQ_USERNAME");
        String password = System.getenv("RABBITMQ_PASSWORD");;

        factory.setHost(host);
//        factory.setHost("localhost");
        factory.setPort(Integer.parseInt(port));
        factory.setUsername(username);
        factory.setPassword(password);
        try  {
            Connection connection = factory.newConnection();
            Channel channel = connection.createChannel();
            this.channel = channel;

            // The parameters here should match the details of the actual queue we're publishing to
            // We can make these also be parameters or hardcode them
            channel.queueDeclare(this.TASK_QUEUE_NAME, false, false, false, null);
        } catch (Exception e) {
            e.printStackTrace();
        }

    }

    public void publish(TranscodingTask task) throws IOException, TimeoutException {
        TaskJSONConverter converter = new TaskJSONConverter();
        String taskString = converter.taskToJSON(task);
        try{
            channel.basicPublish("", this.TASK_QUEUE_NAME, MessageProperties.PERSISTENT_TEXT_PLAIN, taskString.getBytes());
        } catch (Exception e) {
            e.printStackTrace();
        }

    }

//    public static void main(String[] argv) throws Exception {
//        RabbitMQProducer sender = new RabbitMQProducer( "test");
//        sender.publish(new Task(100, 200, 300, 400, TaskStatus.IN_PROGRESS, null));
//    }
}
