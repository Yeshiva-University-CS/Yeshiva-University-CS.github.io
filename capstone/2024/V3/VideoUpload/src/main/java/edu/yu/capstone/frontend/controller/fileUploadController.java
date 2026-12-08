package edu.yu.capstone.frontend.controller;

import edu.yu.capstone.upload.V1Uploader;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;

@CrossOrigin("*")
@RestController
public class fileUploadController {
    private BlockingQueue<String> videoQueue;
    private V1Uploader uploader;
    public fileUploadController(){
        videoQueue = new LinkedBlockingQueue<>();
        uploader = new V1Uploader((LinkedBlockingQueue<String>) videoQueue);
        new Thread(uploader).start();
    }
    @CrossOrigin (origins = "*")
    @PostMapping("/upload")
    public String handleFileUpload(@RequestParam("video") MultipartFile file) {
        System.out.println("file has been received in spring");
        if (file.isEmpty()) {
            return "Please select a file to upload.";
        }

        try {
            // Create a directory to store uploaded videos if it doesn't exist
            String uploadDirectory = "uploads";
            createUploadDirectory(uploadDirectory);

            // Save the file to the upload directory
            String fileName = file.getOriginalFilename();
            Path filePath = Paths.get(uploadDirectory, fileName);
            Files.copy(file.getInputStream(), filePath);
            videoQueue.offer(filePath.toString());

            return "File uploaded successfully.";
        } catch (IOException e) {
            e.printStackTrace();
            return "Failed to upload file: " + e.getMessage();
        }
    }

    private void createUploadDirectory(String directory) throws IOException {
        Path path = Paths.get(directory);
        if (!Files.exists(path)) {
            Files.createDirectories(path);
        }
    }
}
