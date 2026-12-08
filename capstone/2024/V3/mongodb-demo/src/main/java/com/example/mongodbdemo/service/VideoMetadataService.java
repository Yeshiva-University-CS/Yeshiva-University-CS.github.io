package com.example.mongodbdemo.service;

// VideoMetadataService.java
import com.example.mongodbdemo.model.VideoMetadata;
import com.example.mongodbdemo.repository.VideoMetadataRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;

@Service
public class VideoMetadataService {

    @Autowired
    private VideoMetadataRepository repository;

    public VideoMetadata saveMetadata(VideoMetadata metadata) {
        return repository.save(metadata);
    }

    public List<VideoMetadata> getAllMetadata() {
        return repository.findAll();
    }

    public Optional<VideoMetadata> getMetadataById(String id) {
        return repository.findById(id);
    }

    public Optional<VideoMetadata> updateMetadata(String id, VideoMetadata metadata) {
        Optional<VideoMetadata> existingMetadata = repository.findById(id);
        if (existingMetadata.isPresent()) {
            metadata.setId(id);
            return Optional.of(repository.save(metadata));
        } else {
            return Optional.empty();
        }
    }

    public void deleteMetadata(String id) {
        repository.deleteById(id);
    }
}
