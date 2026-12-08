package com.example.mongodbdemo.controller;

import com.example.mongodbdemo.model.VideoList;
import com.example.mongodbdemo.repository.VideoListRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@CrossOrigin("*")
@RestController
@RequestMapping("/video")
public class VideoListController {

    @Autowired
    private VideoListRepository videoListRepository;

    @PostMapping("/addVideo")
    public VideoList addVideoToList(@RequestParam String videoName) {
        VideoList videoList = new VideoList();
        videoList.setVideoName(videoName);
        return videoListRepository.save(videoList);
    }

    @GetMapping("/getAllVideos")
    public List<VideoList> getAllVideos() {
        return videoListRepository.findAll();
    }
}
