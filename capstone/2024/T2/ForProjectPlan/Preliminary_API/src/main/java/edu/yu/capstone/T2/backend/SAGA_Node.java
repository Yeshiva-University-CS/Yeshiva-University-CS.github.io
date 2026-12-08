package edu.yu.capstone.T2.backend;

import com.rabbitmq.client.Channel;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.Producer;
import org.apache.kafka.clients.producer.RecordMetadata;

import java.util.Properties;
import java.util.concurrent.Future;

public class SAGA_Node implements Runnable {
    private final Channel rabbitChannel;
    private final Producer<Long, TransactionDetails> kafka_output;
    //private final RepositoryPatternBase repository_connector;
    private final String topicName;



    public SAGA_Node(Channel rabbitMQChannel,
                     String mongoURI,
                     Properties output_properties,
                     String topic_name){
        this.kafka_output =  new KafkaProducer<>(output_properties);
        this.rabbitChannel = rabbitMQChannel;
        this.topicName = topic_name;


    }




    /**
     * Retrieves the next transaction from the input queue
     * @return the next transaction to be processed by this node
     */
    public TransactionDetails retrieveTransaction(){
        return null;
    }

    /**
     * confirms with the rabbit worker queue to remove the transaction from the equation
     */
    public void confirmTransaction(){

    }

    /**
     * posts the completed transaction to the kafka queue and returns a future
     * @param transaction the completed transaction to be output to the queue of truth
     * @return the future returned by the kafka.send to check for any exceptions
     */
    public Future<RecordMetadata> postTransaction(TransactionDetails transaction){
        return null;
    }

    /**
     * When an object implementing interface {@code Runnable} is used
     * to create a thread, starting the thread causes the object's
     * {@code run} method to be called in that separately executing
     * thread.
     * <p>
     * The general contract of the method {@code run} is that it may
     * take any action whatsoever.
     *
     * @see Thread#run()
     */
    @Override
    public void run() {

    }
}
