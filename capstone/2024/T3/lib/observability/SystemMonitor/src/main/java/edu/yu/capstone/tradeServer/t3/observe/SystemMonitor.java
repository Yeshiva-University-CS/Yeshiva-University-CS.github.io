package edu.yu.capstone.tradeServer.t3.observe;

import java.lang.management.ManagementFactory;
import java.lang.management.OperatingSystemMXBean;
import java.lang.management.RuntimeMXBean;
import java.lang.management.ThreadMXBean;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.util.Properties;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.Producer;
import org.apache.kafka.clients.producer.ProducerRecord;

public class SystemMonitor {

    public final String kafkaUri = "localhost:9092";
    public Producer<String, String> producer;
    public String topicName = "SystemMetrics";

    public static void main(String[] args) {
        ScheduledExecutorService executor = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread t = new Thread(r);
            return t;
        });
 
        SystemMonitor monitor = new SystemMonitor();
        executor.scheduleAtFixedRate(() -> {
            monitor.gatherAndPrintSystemInfo();
        }, 0, 1, TimeUnit.SECONDS);
        
    }

    public SystemMonitor() {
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


    }

    public void gatherAndPrintSystemInfo() {
        try {
            // Operating System and JVM Management Beans
            OperatingSystemMXBean osMXBean = ManagementFactory.getOperatingSystemMXBean();
            RuntimeMXBean runtimeMXBean = ManagementFactory.getRuntimeMXBean();
            ThreadMXBean threadMXBean = ManagementFactory.getThreadMXBean();

            // System and JVM Metrics
            double cpuLoad = osMXBean.getSystemLoadAverage();
            long freeMemory = Runtime.getRuntime().freeMemory();
            long totalMemory = Runtime.getRuntime().totalMemory();
            long maxMemory = Runtime.getRuntime().maxMemory();
            long uptime = runtimeMXBean.getUptime();
            int threadCount = threadMXBean.getThreadCount();

            // Simplified Network Info
            String hostAddress = getHostAddress();
            boolean internetReachable = isInternetReachable();

            String payload = String.format("{\n" +
                    "  \"cpuLoad\": %.2f,\n" +
                    "  \"memoryUsage\": {\n" +
                    "    \"freeMemoryMB\": %d,\n" +
                    "    \"totalMemoryMB\": %d,\n" +
                    "    \"maxMemoryMB\": %d\n" +
                    "  },\n" +
                    "  \"uptimeMillis\": %d,\n" +
                    "  \"threadCount\": %d,\n" +
                    "  \"network\": {\n" +
                    "    \"hostAddress\": \"%s\",\n" +
                    "    \"internetReachable\": %b\n" +
                    "  }\n" +
                    "}\n",
                    cpuLoad,
                    freeMemory / (1024 * 1024),
                    totalMemory / (1024 * 1024),
                    maxMemory / (1024 * 1024),
                    uptime,
                    threadCount,
                    hostAddress,
                    internetReachable);

            // The key is the current time and the value is the metrics
            producer.send(new ProducerRecord<String, String>(this.topicName, String.valueOf(System.currentTimeMillis()), payload));

            // Structured Output (JSON-like Format)
            System.out.println(payload);
        } catch (Exception e) {
            e.printStackTrace();
        }
    }

    private static String getHostAddress() {
        try {
            return InetAddress.getLocalHost().getHostAddress();
        } catch (UnknownHostException e) {
            return "Unknown";
        }
    }

    private static boolean isInternetReachable() {
        try {
            InetAddress address = InetAddress.getByName("google.com");
            return address.isReachable(1000); // Timeout = 1000ms
        } catch (Exception e) {
            return false;
        }
    }
}