package demo;

import java.util.HashMap;
import java.util.Map;

import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.BuiltinExchangeType;
import com.rabbitmq.client.Channel;

/**
 * @author Shai Vadnai
 * @date 2023-02-20
 * 
 * @description
 *              This class will create two queues (default_queue1 and
 *              default_queue2) and bind them to a header exchange
 *              (default_exchange).
 *              It will then sleep 25 seconds and unbind default_queue1 from the
 *              exchange and rebind with a new header -- this will cause the consumer of said queue to stop
 *              receiving messages with the old header.
 */

public class QueueConfiguration {
    public final static String EXCHANGE_NAME = "default_exchange";
    public final static String QUEUE_NAME1 = "default_queue1";
    public final static String QUEUE_NAME2 = "default_queue2";

    public static void main(String[] args) throws Exception {

        ConnectionFactory factory = new ConnectionFactory();
        factory.setHost("localhost");
        try (Connection connection = factory.newConnection();
                Channel channel = connection.createChannel()) {

            Map<String, Object> exchangeConfig1 = new HashMap<String, Object>();
            exchangeConfig1.put("1", "1");
            exchangeConfig1.put("2", "2");
            exchangeConfig1.put("x-match", "any");

            Map<String, Object> exchangeConfig2 = new HashMap<String, Object>();
            exchangeConfig2.put("2", "2");
            

            // Create two queues + exchange and bind them to the exchange with the same headers (1,2 so all messages go to both queues)
            channel.queueDeclare(QUEUE_NAME1, false, false, false, null);
            channel.queueDeclare(QUEUE_NAME2, false, false, false, null);

            channel.exchangeDeclare(EXCHANGE_NAME, BuiltinExchangeType.HEADERS, false, false, null);

            channel.queueBind(QUEUE_NAME1, EXCHANGE_NAME, "", exchangeConfig1);
            channel.queueBind(QUEUE_NAME2, EXCHANGE_NAME, "", exchangeConfig1);


            //sleep 25 seconds and unbind queue1 from the exchange and rebind with only one of the headers (2) -- Q1 will only receive odd number messages
            Thread.sleep(25000);

            channel.queueUnbind(QUEUE_NAME1, EXCHANGE_NAME, "", exchangeConfig1);
            channel.queueBind(QUEUE_NAME1, EXCHANGE_NAME, "", exchangeConfig2);

        }
    }

}
