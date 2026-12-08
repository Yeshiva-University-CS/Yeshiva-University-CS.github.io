package com.example.demo.client;

import com.example.demo.model.VideoList;
import org.springframework.http.*;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;

import java.util.List;

public class VideoListControllerTest {

    private static final String BASE_URL = "http://localhost:8080"; // Base URL of the API

    public static void main(String[] args) {
        RestTemplate restTemplate = new RestTemplate(); // Create a RestTemplate instance



        // Test GET endpoint
        testGetAllVideos(restTemplate);

        // Test POST endpoint
        testAddVideoToList(restTemplate);

        // Test GET endpoint
        testGetAllVideos(restTemplate);
    }

    private static void testGetAllVideos(RestTemplate restTemplate) {
        ResponseEntity<List> responseEntity = restTemplate.exchange(BASE_URL + "/video/getAllVideos", HttpMethod.GET, null, List.class);
        List<VideoList> videoList = responseEntity.getBody();
        System.out.println("All Videos: " + videoList);
    }

    private static void testAddVideoToList(RestTemplate restTemplate) {
        String videoName = "test-video.mp4";

        // Create a MultiValueMap to hold request parameters
        MultiValueMap<String, String> requestBody = new LinkedMultiValueMap<>();
        requestBody.add("videoName", videoName);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_FORM_URLENCODED);

        // Create a HttpEntity with request body and headers
        HttpEntity<MultiValueMap<String, String>> requestEntity = new HttpEntity<>(requestBody, headers);

        // Send POST request with the HttpEntity
        ResponseEntity<VideoList> responseEntity = restTemplate.postForEntity(BASE_URL + "/video/addVideo", requestEntity, VideoList.class);
        VideoList addedVideo = responseEntity.getBody();
        System.out.println("Added Video: " + addedVideo);
    }

}
