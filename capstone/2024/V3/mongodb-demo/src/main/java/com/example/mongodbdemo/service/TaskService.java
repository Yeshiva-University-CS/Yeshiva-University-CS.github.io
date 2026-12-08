package com.example.mongodbdemo.service;


import com.example.mongodbdemo.model.Task;
import com.example.mongodbdemo.model.TaskUpdate;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Sinks;

@Service
public class TaskService {
    private final Sinks.Many<TaskUpdate> taskSink;
    private final Flux<TaskUpdate> taskUpdates;

    public TaskService() {
        this.taskSink = Sinks.many().unicast().onBackpressureBuffer();
        this.taskUpdates = this.taskSink.asFlux().publish().autoConnect();
    }

    public void emitTaskUpdate(TaskUpdate task) {
        this.taskSink.tryEmitNext(task);
    }

    public Flux<TaskUpdate> getTaskUpdates() {
        return this.taskUpdates;
    }


}
