package edu.yu.capstone.tradeServer.t3.observe;

import com.mongodb.client.MongoClients;
import com.mongodb.client.MongoClient;
import com.mongodb.client.MongoDatabase;
import com.mongodb.client.MongoCollection;

import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.Producer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.bson.Document;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.Properties;
import java.util.StringJoiner;

public class ProcessMonitor {

    private final String processId;
    private MongoClient mongoClient;
    private MongoDatabase database;
    private MongoCollection<Document> collection;

    public final String kafkaUri = "localhost:9092";
    public Producer<String, String> producer;
    public String topicName = "ProcessMetrics";

    public ProcessMonitor(String processId) {
        this.processId = processId;
        // Initialize MongoDB connection
        initializeMongoDB();

        Properties props = new Properties();
        // Assign localhost id
        props.put("bootstrap.servers", this.kafkaUri);

        // Set acknowledgements for producer requests.
        props.put("acks", "all");

        // If the request fails, the producer can automatically retry,
        props.put("retries", 0);

        // Specify buffer size in config
        props.put("batch.size", 16384);

        // Reduce the no of requests less than 0
        props.put("linger.ms", 1);

        // The buffer.memory controls the total amount of memory available to the
        // producer for buffering.
        props.put("buffer.memory", 33554432);

        props.put("key.serializer",
                "org.apache.kafka.common.serialization.StringSerializer");

        props.put("value.serializer",
                "org.apache.kafka.common.serialization.StringSerializer");

        this.producer = new KafkaProducer<>(props);
        // initializeMongoDB();
    }

    private void initializeMongoDB() {
        // Connect to MongoDB. Adjust the connection string as necessary.
        mongoClient = MongoClients.create("mongodb://root:REDACTED@localhost:27017");
        database = mongoClient.getDatabase("monitoringDb");
        collection = database.getCollection("processMonitoring");
    }

    public void startMonitoring() {
        if (!isPidValid()) {
            System.out.println("The specified PID does not exist: " + processId);
            return;
        }

        Thread daemonThread = new Thread(() -> {
            while (!Thread.currentThread().isInterrupted()) {
                String processInfo = getProcessInfo();
                // Instead of printing, insert into MongoDB
                insertProcessInfoIntoMongoDB(processInfo);
                publishInfoToKafka(processInfo);
                try {
                    Thread.sleep(1000); // Sleep for 1 second
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt(); // Restore the interrupted status
                    System.out.println("Monitoring interrupted.");
                }
            }
        });

        daemonThread.setDaemon(true); // Ensure this thread doesn't prevent JVM shutdown
        daemonThread.start();
    }

    private void insertProcessInfoIntoMongoDB(String processInfo) {
        Document doc = Document.parse("{processInfo: '" + processInfo.replace("'", "\\'") + "'}");
        collection.insertOne(doc);
    }

    private void publishInfoToKafka(String processInfo) {

        producer.send(new ProducerRecord<String, String>(this.topicName, String.valueOf(System.currentTimeMillis()),
                processInfo));

    }

    private String getProcessInfo() {
        String command = "ps -p " + this.processId + " -o %cpu,%mem,cmd,pid,ppid,user,thcount";
        try {
            Process process = Runtime.getRuntime().exec(command);
            BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()));

            String line;
            StringJoiner joiner = new StringJoiner("\n");
            while ((line = reader.readLine()) != null) {
                joiner.add(line);
            }

            process.waitFor();
            return joiner.toString();
        } catch (Exception e) {
            e.printStackTrace();
            return "Failed to retrieve process information.";
        }
    }

    private boolean isPidValid() {
        try {
            Process process = Runtime.getRuntime().exec("ps -p " + processId);
            BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()));
            reader.readLine(); // Skip the header line
            return reader.readLine() != null; // If there's another line, the PID exists
        } catch (Exception e) {
            e.printStackTrace();
            return false;
        }
    }
}