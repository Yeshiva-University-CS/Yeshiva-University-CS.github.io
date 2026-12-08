package edu.yu.cs.capstone.ClientDataRoutingService;

import java.time.Duration;
import java.util.Collections;
import java.util.Properties;
import java.net.Socket;
import java.net.SocketAddress;
import java.io.IOException;
import java.io.PrintWriter;

import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import com.google.gson.Gson;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ConcurrentHashMap;

public class KafkaMessageConsumer {

    private KafkaConsumer<String, String> consumer;
    private BlockingQueue<Runnable> messagesQueue;
    private ConcurrentHashMap<String, SocketAddress> clientIdsToServerAddresses;
    private Gson gson = new Gson();
    private static Logger logger = LogManager.getLogger(KafkaMessageConsumer.class);

    public KafkaMessageConsumer(BlockingQueue<Runnable> messagesQueue, String bootstrapServers){
        if(messagesQueue == null || bootstrapServers == null || bootstrapServers.isEmpty()){
            throw new IllegalArgumentException("Arguments must not be null or empty");
        }
        Properties props = new Properties();
        props.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, "market_value");
        this.consumer = new KafkaConsumer<>(props);
        this.consumer.subscribe(Collections.singletonList("market_value"));
        logger.info("Kafka consumer subscribed successfully");
        this.messagesQueue = messagesQueue;
        this.clientIdsToServerAddresses = new ConcurrentHashMap<>();
    }

    public void start(){
        try{
            while(true){
                ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(300));
                records.forEach(record -> {
                    this.messagesQueue.add(() -> {
                        DataMessage message = this.gson.fromJson(record.value(), DataMessage.class);
                        send(record.key(), message);
                    });
                });
                logger.info("Sent " + records.count() + "records");
                Thread.sleep(300);
            }            
        }catch(InterruptedException interrupt){
            logger.warn("Sleep interrupted");
        }finally{
            this.consumer.close();
        }
    }
    //Sends the provided message over TCP
    private void send(String clientId, DataMessage m){
        /*
         * TODO Retrieve TCP/IP address of server servicing clientId (@param)
         * 
         */
        
        try {
            Socket conn = new Socket();
            conn.connect(this.clientIdsToServerAddresses.get(clientId));
            m.setClientId(clientId);
            String dataString = this.gson.toJson(m);
            PrintWriter out = new PrintWriter(conn.getOutputStream(), true);
            out.println(dataString);
            conn.close();
        } catch (IOException e) {
            logger.fatal("Socket failure: ", e);
        }
    }

    public class DataMessage {
        private String clientId;
        private final String symbol;
        private final int quantity;
        private final double price;
        private final double marketValue;
        public DataMessage(String symbol, int quantity, double price, double marketValue){
            this.symbol = symbol;
            this.quantity = quantity;
            this.price = price;
            this.marketValue = marketValue;
        }
    
        public void setClientId(String clientId){
            this.clientId = clientId;
        }
    }
}
