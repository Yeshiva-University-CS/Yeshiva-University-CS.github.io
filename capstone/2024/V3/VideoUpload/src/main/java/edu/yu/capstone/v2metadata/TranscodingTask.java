package edu.yu.capstone.v2metadata;

import java.util.Map;

/**
 * Represents a transcoding task
 */

public interface TranscodingTask {

    // Get job ID of this task
    public String getJobId();

    // Get task ID
    public String getTaskId();
    public Map getMap();
    public String getBucketPull();
    public String getBucketPush();
    public String getResolution();
    public String getUploadName();
    public TaskStatus getStatus();
    public int getRequeueNumber();





}