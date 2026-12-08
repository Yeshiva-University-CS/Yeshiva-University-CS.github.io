package com.example.mongodbdemo.controller;

import com.example.mongodbdemo.model.*;
import com.example.mongodbdemo.repository.TaskRepository;
import com.example.mongodbdemo.repository.TaskUpdateRepository;
import com.example.mongodbdemo.service.TaskService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.stereotype.Component;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Sinks;

import java.util.List;

@RestController
@RequestMapping("/tasks")
public class TaskController {

    private final Sinks.Many<TaskUpdate> sink;


    @Autowired
    private TaskRepository taskRepository;

    @Autowired // Add this annotation to inject TaskUpdateRepository
    private TaskUpdateRepository taskUpdateRepository;
    private final TaskService taskService;

    @Autowired
    public TaskController(TaskRepository taskRepository, TaskService taskService) {
        this.taskRepository = taskRepository;
        this.taskService = taskService;
        this.sink = Sinks.many().multicast().onBackpressureBuffer();
    }

    @GetMapping("/events/stream")
    public Flux<ServerSentEvent<TaskUpdate>> streamTaskUpdates() {
        return sink.asFlux().map(taskUpdate -> ServerSentEvent.builder(taskUpdate).build());
    }

    @GetMapping
    public List<Task> getAllTasks() {
        return taskRepository.findAll();
    }

    @GetMapping("/job/{jobId}")
    public List<Task> getTasksByJobId(@PathVariable String jobId) {
        return taskRepository.findByJobId(jobId);
    }

    @GetMapping("/task/{taskId}")
    public Task getTaskByTaskId(@PathVariable String taskId) {
        return taskRepository.findByTaskId(taskId);
    }

//    @GetMapping("/taskUpdate/{taskId}")
//    public TaskUpdate getTaskUpdateByTaskId(@PathVariable String taskId) {
//        return taskRepository.findByTaskUpdateId(taskId);
//    }

    @PostMapping("/add")
    public Task addTask(@RequestBody Task task) {
        return taskRepository.save(task);
    }

    @GetMapping("/taskUpdates")
    public List<TaskUpdate> getAllTaskUpdates() {
        return taskUpdateRepository.findAll();
    }

    public record TaskUpdateRequest(EventType eventType, EventName eventName, TaskStatus status, Integer requeueNum) {}


    @PutMapping("/update/{taskId}")
    public TaskUpdate updateTask(@PathVariable String taskId, @RequestBody TaskUpdateRequest updateRequest) {

        EventType eventType = updateRequest.eventType;
        EventName eventName = updateRequest.eventName;
        TaskStatus status = updateRequest.status;
        Integer requeueNum = updateRequest.requeueNum;
        TaskUpdate taskUpdate = new TaskUpdate(taskId, eventType, eventName, status, requeueNum);
        sink.tryEmitNext(taskUpdate);

        return taskUpdateRepository.save(taskUpdate); // Use the save method to save TaskUpdate
    }
}




