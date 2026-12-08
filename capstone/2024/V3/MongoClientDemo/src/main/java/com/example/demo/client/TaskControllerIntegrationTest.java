package com.example.demo.client;

import com.example.demo.model.*;
import org.junit.jupiter.api.Test;
import org.springframework.http.*;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

public class TaskControllerIntegrationTest {

    private static final String BASE_URL = "http://localhost:8080"; // Base URL of the API

    @Test
    void testAddTask() {
        RestTemplate restTemplate = new RestTemplate();

        // Set up the task data to be added
        Task taskToAdd = new Task();
        taskToAdd.setTaskId("456");
        taskToAdd.setStatus(TaskStatus.FAILED);
        taskToAdd.setRequeueNumber(4);
        taskToAdd.setBucketPull("bucket3");
        taskToAdd.setBucketPush("buuuuuu");
        taskToAdd.setResolution("hello");
        taskToAdd.setUploadName("yup");
        taskToAdd.setJobId("777");
        taskToAdd.setSegmentsToPartition(new HashMap<>());
        // Set properties of the task as needed

        // Create HttpHeaders with application/json content type
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // Create HttpEntity with the task data and headers
        HttpEntity<Task> requestEntity = new HttpEntity<>(taskToAdd, headers);

        // Make the API call to add the task
        ResponseEntity<Task> addedTaskResponse = restTemplate.postForEntity(BASE_URL + "/tasks/add", requestEntity, Task.class);

        // Assert the response status code is OK (200)
        assertEquals(HttpStatus.OK, addedTaskResponse.getStatusCode());

        // Assert the added task object is not null
        Task addedTask = addedTaskResponse.getBody();
        // Add further assertions as needed to validate the added task
    }
    @Test
    void testAddTaskUpdate() {
        RestTemplate restTemplate = new RestTemplate();

        updateTask(restTemplate, "457");
    }


    private ResponseEntity<Task> updateTask(RestTemplate restTemplate, String taskIdToUpdate) {
        // Set the URL for the endpoint
        String url = BASE_URL + "/tasks/update/{taskId}";

        // Create HttpHeaders with application/json content type
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // Create a map to hold the request parameters
        Map<String, Object> requestBody = new HashMap<>();
        requestBody.put("taskId", taskIdToUpdate);
        requestBody.put("eventType", EventType.STANDARD);
        requestBody.put("eventName", EventName.FAILED_TO_PROCESS_VIDEO);
        requestBody.put("status", TaskStatus.FAILED);
        requestBody.put("requeueNum", 3);

        // Create HttpEntity with the request body and headers
        HttpEntity<Map<String, Object>> requestEntity = new HttpEntity<>(requestBody, headers);

        // Make the API call using RestTemplate exchange method
        ResponseEntity<Task> responseEntity = restTemplate.exchange(
                url,
                HttpMethod.POST, // Use HttpMethod.POST as your endpoint is a POST endpoint
                requestEntity,
                Task.class,
                taskIdToUpdate
        );

        return responseEntity;
    }


    @Test
    public void getTaskByTaskId() {
        // Set the URL for the endpoint
        RestTemplate restTemplate = new RestTemplate();
        String url = BASE_URL + "/tasks/task/{taskId}";

        // Make the API call using RestTemplate getForObject method
        Task t = restTemplate.getForObject(url, Task.class, "456");
        System.out.println(t.toString());
        System.out.println(t.getStatus());
        System.out.println(t.getBucketPull());
        System.out.println(t.getBucketPush());
        System.out.println(t.getSegmentsToPartition());
    }


    // Add tests for other controller methods similarly
}
