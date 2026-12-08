package com.example.mongodbdemo.repository;

import com.example.mongodbdemo.model.TaskUpdate;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface TaskUpdateRepository extends MongoRepository<TaskUpdate, String> {

    List<TaskUpdate> findAll(); // Define a method to find all TaskUpdate entities
    TaskUpdate save(TaskUpdate taskUpdate); // Define a new method for saving TaskUpdate

}
