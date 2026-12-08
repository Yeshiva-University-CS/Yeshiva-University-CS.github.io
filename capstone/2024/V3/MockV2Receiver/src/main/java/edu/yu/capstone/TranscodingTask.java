package edu.yu.capstone;

import java.util.Map;

/**
 * Represents a transcoding task
 */

public interface TranscodingTask {

    // Get job ID of this task
    public int getJobId();

    // Get task ID
    public int getTaskId();
    public Map getMap();
    public String getBucketPull();
    public String getBucketPush();
    public String getResolution();
    public String getUploadName();
    public TaskStatus getStatus();
    public int getRequeueNumber();





}