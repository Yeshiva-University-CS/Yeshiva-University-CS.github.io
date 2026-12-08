package edu.yu.capstone.requeue;

import edu.yu.capstone.upload.RabbitMQProducer;
import edu.yu.capstone.v2metadata.Task;
import org.springframework.web.client.RestTemplate;

import java.io.IOException;
import java.util.concurrent.TimeoutException;

public class StatusListener{
    private boolean running = true;
    private RabbitMQProducer producer;
    private String baseUrl;

    public StatusListener(RabbitMQProducer producer) {
        this.producer = producer;
        this.baseUrl = System.getenv("MONGO_BASE_URL");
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

    public void requeue(TaskUpdate update) {
        String endpoint = baseUrl + "/tasks/task/" + update.getTaskId();
        RestTemplate restTemplate = new RestTemplate();
        // Make the API call using RestTemplate getForObject method
        Task t = restTemplate.getForObject(endpoint, Task.class, "456");
        Task newTask = new Task(t.getJobId(),t.getTaskId(),t.getMap(),t.getBucketPull(),t.getBucketPush(),t.getResolution(),t.getUploadName(),update.getStatus(), update.getRequeueNum());
        try {
            producer.publish(newTask);
        } catch (IOException | TimeoutException e) {
            throw new RuntimeException(e);
        }

    }

    public void stop(){
        running = false;
    }
}
