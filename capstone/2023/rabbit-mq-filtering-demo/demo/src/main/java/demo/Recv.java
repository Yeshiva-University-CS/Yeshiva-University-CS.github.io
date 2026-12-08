package demo;

import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.DeliverCallback;
import java.nio.charset.StandardCharsets;


/**
 * @author Shai Vadnai
 * @date 2023-02-20
 * 
 * @description
 * This class will start up two consumer threads that will listen to the two queues default_queue1 and default_queue2.
 * 
 */

public class Recv {
    private final static String QUEUE_NAME1 = "default_queue1";
    private final static String QUEUE_NAME2 = "default_queue2";

    public static void main(String[] argv) throws Exception {
        Thread t1 = new Thread(new ReceivingRunnable(QUEUE_NAME1));
        Thread t2 = new Thread(new ReceivingRunnable(QUEUE_NAME2));
        t1.start();
        t2.start();
    }

    public static class ReceivingRunnable implements Runnable {
        private String queueName;

        ReceivingRunnable(String queueName) {
            this.queueName = queueName;
        }

        @Override
        public void run() {
            ConnectionFactory factory = new ConnectionFactory();
            factory.setHost("localhost");
            try {
                Connection connection = factory.newConnection();
                Channel channel = connection.createChannel();

                channel.queueDeclare(queueName, false, false, false, null);
                System.out.println(" [*] Waiting for messages. To exit press CTRL+C " + queueName);

                DeliverCallback deliverCallback = (consumerTag, delivery) -> {
                    String message = new String(delivery.getBody(), StandardCharsets.UTF_8);
                    System.out.println(" [x] Received '" + queueName + " " + message + "'");
                };
                channel.basicConsume(queueName, true, deliverCallback, consumerTag -> {
                });
            } catch (Exception e) {
                System.out.println(e);
                Thread.currentThread().interrupt();
            }
        }

    }
}