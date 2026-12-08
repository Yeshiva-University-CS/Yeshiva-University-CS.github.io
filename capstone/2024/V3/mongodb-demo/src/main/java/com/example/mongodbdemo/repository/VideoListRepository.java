package com.example.mongodbdemo.repository;

import com.example.mongodbdemo.model.VideoList;
import org.springframework.data.mongodb.repository.MongoRepository;

public interface VideoListRepository extends MongoRepository<VideoList, String> {
    VideoList findFirstBy();
}
