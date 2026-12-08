package com.example.mongodbdemo.controller;

import com.example.mongodbdemo.service.TaskService;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Flux;

@RestController
@RequestMapping("/tasks/events")
public class TaskEventController {

    private final Flux<ServerSentEvent<String>> eventFlux;

    public TaskEventController(TaskService taskService) {
        this.eventFlux = taskService.getTaskUpdates()
                .map(task -> ServerSentEvent.<String> builder()
                        .event("task-update")
                        .data(task.toString()) // Convert task to string or customize as needed
                        .build());
    }

    @GetMapping(value = "/stream", produces = "text/event-stream")
    public Flux<ServerSentEvent<String>> streamEvents() {
        return this.eventFlux;
    }
}
