package com.example.mongodbdemo.model;

import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

@Document(collection = "videos")
public class VideoMetadata {

    @Id
    private String id;
    private String manifestFile;
    private String s3Location;
    private String user;
    private String status;
    private int bitrate;
    private String fileName;
    private String objectKey;

    // Getters and setters
    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public void setManifestFile(String manifestFile) {
        this.manifestFile = manifestFile;
    }

    public void setS3Location(String s3Location) {
        this.s3Location = s3Location;
    }

    public void setUser(String user) {
        this.user = user;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public void setBitrate(int bitrate) {
        this.bitrate = bitrate;
    }

    public void setFileName(String fileName) {
        this.fileName = fileName;
    }

    public void setObjectKey(String objectKey) {
        this.objectKey = objectKey;
    }
// Other getters and setters...

    public String getManifestFile() {
        return manifestFile;
    }

    public String getS3Location() {
        return s3Location;
    }

    public String getUser() {
        return user;
    }

    public String getStatus() {
        return status;
    }

    public int getBitrate() {
        return bitrate;
    }

    public String getFileName() {
        return fileName;
    }

    public String getObjectKey() {
        return objectKey;
    }
}
