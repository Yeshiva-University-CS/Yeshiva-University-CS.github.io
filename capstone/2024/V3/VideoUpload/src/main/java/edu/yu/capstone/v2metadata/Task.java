package edu.yu.capstone.v2metadata;

import java.util.Map;

public class Task implements TranscodingTask {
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

    @Override
    public String getJobId() {
        return this.jobId;
    }

    @Override
    public String getTaskId() {
        return this.taskId;
    }

    @Override
    public Map getMap() {
        return this.segmentsToPartition;
    }

    @Override
    public String getBucketPull() {
        return bucketPull;
    }

    @Override
    public String getBucketPush() {
        return this.bucketPush;
    }

    @Override
    public String getResolution() {
        return this.resolution;
    }

    @Override
    public String getUploadName() {
        return this.uploadName;
    }

    @Override
    public TaskStatus getStatus() {
        return this.status;
    }

    @Override
    public int getRequeueNumber() {
        return this.requeueNumber;
    }
    @Override
    public String toString(){
        StringBuilder sb = new StringBuilder();
        for(Map.Entry<String,String> e:segmentsToPartition.entrySet()){
            sb.append(e.getKey());
            sb.append("=");
            sb.append(e.getValue() + "; ");
        }
        return "{\njobId: " + jobId + "\ntaskId: " + taskId + "\nuploadName: " + uploadName + "\nrequeueNumber: " + requeueNumber + sb.toString() + "\n }";
    }
}