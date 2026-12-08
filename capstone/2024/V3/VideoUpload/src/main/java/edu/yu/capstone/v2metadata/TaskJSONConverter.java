package edu.yu.capstone.v2metadata;

import com.google.gson.Gson;
import edu.yu.capstone.v2metadata.Task;
import edu.yu.capstone.v2metadata.TaskJSONConversionUtility;
import edu.yu.capstone.v2metadata.TranscodingTask;

public class TaskJSONConverter implements TaskJSONConversionUtility {

    private final Gson gson;

    public TaskJSONConverter() {
        this.gson = new Gson();
    }

    @Override
    public String taskToJSON(TranscodingTask task) {
        return gson.toJson(task);
    }

    @Override
    public TranscodingTask jsonTask(String taskJSON) {
        return gson.fromJson(taskJSON, Task.class);
    }

//    public static void main(String[] args) {
//        TranscodingTask task = new Task(100, 200, 300, 400, TaskStatus.IN_PROGRESS, null);
//        TaskJSONConversionUtility converter = new TaskJSONConverter();
//        String JSON = converter.taskToJSON(task);
//        System.out.println("JSON: " + JSON);
//        TranscodingTask reconstructedTask = converter.jsonTask(JSON);
//        System.out.println("Reconstructed task: " + reconstructedTask);
//    }
}