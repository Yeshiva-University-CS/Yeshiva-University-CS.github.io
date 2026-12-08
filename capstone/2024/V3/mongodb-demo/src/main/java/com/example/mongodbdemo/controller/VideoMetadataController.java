package com.example.mongodbdemo.controller;

// VideoMetadataController.java
import com.example.mongodbdemo.model.VideoMetadata;
import com.example.mongodbdemo.service.VideoMetadataService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Optional;

@RestController
@RequestMapping("/videos")
public class VideoMetadataController {

    @Autowired
    private VideoMetadataService service;

    @PostMapping
    public ResponseEntity<String> saveMetadata(@RequestBody VideoMetadata metadata) {
        try {
            VideoMetadata savedMetadata = service.saveMetadata(metadata);
            return ResponseEntity.status(HttpStatus.CREATED).body(savedMetadata.getId());
        } catch (Exception e) {
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(e.getMessage());
        }
    }

    @GetMapping
    public ResponseEntity<List<VideoMetadata>> getAllMetadata() {
        List<VideoMetadata> metadataList = service.getAllMetadata();
        return ResponseEntity.ok(metadataList);
    }

    @GetMapping("/{id}")
    public ResponseEntity<VideoMetadata> getMetadataById(@PathVariable String id) {
        Optional<VideoMetadata> metadata = service.getMetadataById(id);
        return metadata.map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }

    @PutMapping("/{id}")
    public ResponseEntity<VideoMetadata> updateMetadata(@PathVariable String id, @RequestBody VideoMetadata metadata) {
        try {
            Optional<VideoMetadata> updatedMetadata = service.updateMetadata(id, metadata);
            return updatedMetadata.map(ResponseEntity::ok)
                    .orElseGet(() -> ResponseEntity.notFound().build());
        } catch (Exception e) {
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(null);
        }
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteMetadata(@PathVariable String id) {
        try {
            service.deleteMetadata(id);
            return ResponseEntity.noContent().build();
        } catch (Exception e) {
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).build();
        }
    }
}


