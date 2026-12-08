package edu.yu.cs.capstone.ClientDataRoutingService;

import java.io.InputStream;
import java.util.Properties;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;


public class RoutingService {
    KafkaMessageConsumer consumer;
    ThreadPoolExecutor threadPool;
    BlockingQueue<Runnable> outgoingMessages;
    private static Logger logger = LogManager.getLogger(RoutingService.class);

    public RoutingService(){
        String bootstrapServers = "";
        try (InputStream is = RoutingService.class.getResourceAsStream("/config.properties")) {
            Properties props = new Properties();
            props.load(is);
            bootstrapServers = props.getProperty("bootstrapServers");
        } catch (Exception e) {
            logger.warn("Failed to load Properties", e);
        }
        this.outgoingMessages = new ArrayBlockingQueue<>(0); 
        this.consumer = new KafkaMessageConsumer(this.outgoingMessages, bootstrapServers);
    }
    public void start(){
        this.threadPool = new ThreadPoolExecutor(8, 8, 0L, TimeUnit.MILLISECONDS, this.outgoingMessages);
        this.consumer.start();
    }


    /*
     * 1. Consume from assigned Kafka partition
     * 2. Route updates to the relevant blotter node
     * -- Use Zookeeper to determine relevant node
     * -- What about server side events? Spring Boot? https://medium.com/codimis/what-is-server-sent-event-sse-and-how-to-use-it-in-java-spring-boot-7f4ffa828882
     * -- Question - Should blotter nodes be polling for updates, or should they be streamed in real time
     */
}
