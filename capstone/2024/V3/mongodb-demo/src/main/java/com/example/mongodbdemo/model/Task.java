package com.example.mongodbdemo.model;

import lombok.Data;
import lombok.NoArgsConstructor;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

import java.util.HashMap;
import java.util.List;
import java.util.Map;


@Data
@NoArgsConstructor  // Add this annotation to generate a default constructor
@Document(collection = "tasks")
public class Task {

    @Id
    private String jobId;
    private String taskId;
    private Map<String, String> segmentsToPartition;
    private String bucketPull;
    private String bucketPush;
    private String resolution;
    private String uploadName;
    private TaskStatus status;
    private int requeueNumber;


    public Task(String jobId, String taskId, Map<String, String> segmentsToPartition, String bucketPull, String bucketPush, String resolution, String uploadName, TaskStatus status, int requeueNumber) {
        this.jobId = jobId;
        this.taskId = taskId;
        this.segmentsToPartition = segmentsToPartition;
        this.bucketPull = bucketPull;
        this.bucketPush = bucketPush;
        this.resolution = resolution;
        this.uploadName = uploadName;
        this.status = status;
        this.requeueNumber = requeueNumber;
    }

    public String getJobId() {
        return this.jobId;
    }

    public String getTaskId() {
        return this.taskId;
    }

    public Map getMap() {
        return this.segmentsToPartition;
    }

    public String getBucketPull() {
        return bucketPull;
    }

    public String getBucketPush() {
        return this.bucketPush;
    }

    public String getResolution() {
        return this.resolution;
    }

    public String getUploadName() {
        return this.uploadName;
    }


    public TaskStatus getStatus() {
        return this.status;
    }

    public int getRequeueNumber() {
        return this.requeueNumber;
    }
    @Override
    public String toString(){
        StringBuilder sb = new StringBuilder();
        for(Map.Entry<String,String> e:segmentsToPartition.entrySet()){
            sb.append(e.getKey());
            sb.append(e.getValue());
        }
        return "{\njobId: " + jobId + "\ntaskId: " + taskId + "\nuploadName: " + uploadName + "\nrequeueNumber: " + requeueNumber + sb.toString() + "\n }";
    }
}
