package demo;

import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.Connection;

import java.util.HashMap;
import java.util.Map;

import com.rabbitmq.client.AMQP;
import com.rabbitmq.client.Channel;

/**
 * @author Shai Vadnai
 * @date 2023-02-20
 * 
 * @description
 *              This class will send messages to the default_exchange with a
 *              header
 *              of 1 or 2.
 */

public class Send {
    public final static String EXCHANGE_NAME = "default_exchange";

    public static void main(String[] args) throws Exception {
        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("localhost");
        try (Connection connection = factory.newConnection();
                Channel channel = connection.createChannel()) {

            for (int i = 0; i < 10; i++) {
                String message = String.valueOf(i);

                String header = null;
                if (i % 2 == 0)
                    header = "1";
                else
                    header = "2";

                Map<String, Object> headers = new HashMap<String, Object>();
                headers.put(header, header);
                channel.basicPublish(EXCHANGE_NAME, "", new AMQP.BasicProperties.Builder().headers(headers).build(),
                        message.getBytes("UTF-8"));

                System.out.println(" [x] Sent '" + message + "'");

                Thread.sleep(5000);
            }

        }
    }
}
