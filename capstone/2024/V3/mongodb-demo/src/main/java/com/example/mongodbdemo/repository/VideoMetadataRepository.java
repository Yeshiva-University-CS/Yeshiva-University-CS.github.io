package com.example.mongodbdemo.repository;

import com.example.mongodbdemo.model.VideoMetadata;
import org.springframework.data.mongodb.repository.MongoRepository;

public interface VideoMetadataRepository extends MongoRepository<VideoMetadata, String> {
}