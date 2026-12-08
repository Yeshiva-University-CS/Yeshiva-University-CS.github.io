package com.example.mongodbdemo.repository;

import com.example.mongodbdemo.model.Task;
import com.example.mongodbdemo.model.TaskUpdate;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.data.mongodb.repository.Tailable;
import reactor.core.publisher.Flux;
import org.springframework.stereotype.Repository; // Add this import

import java.util.List;

@Repository // Add this annotation
public interface TaskRepository extends MongoRepository<Task, String> {

    List<Task> findByJobId(String jobId);
    Task findByTaskId(String taskId);
//    TaskUpdate findByTaskUpdateId(String taskId);
}
