package com.github.koop.queryprocessor.gateway.StorageServices;

import com.github.koop.queryprocessor.processor.MultipartUploadResult;

import java.io.InputStream;
import java.nio.file.*;
import java.util.List;

public class LocalFileStorage implements StorageService {

    private final Path rootDir;

    public LocalFileStorage(String baseDir){
        this.rootDir = Paths.get(baseDir);
        try{
            Files.createDirectories(rootDir);
        }catch(Exception e){
            throw new RuntimeException("Failed to create root storage directory", e);
        }
    }

    @Override
    public StorageResult putObject(String bucket, String key, InputStream data, long length) throws Exception {
        Path bucketPath = rootDir.resolve(bucket);
        Files.createDirectories(bucketPath);
        Path dest = bucketPath.resolve(key);
        Files.copy(data, dest, StandardCopyOption.REPLACE_EXISTING);
        System.out.println("[LocalFileStorage] Saved: " + dest);
        return StorageResult.success();
    }

    // UPDATED: Return GetObjectResult with both the stream and the exact file size
    @Override
    public GetObjectResult getObject(String bucket, String key) throws Exception {
        Path filePath = rootDir.resolve(bucket).resolve(key);
        if(Files.exists(filePath)){
            long size = Files.size(filePath);
            System.out.println("[LocalFileStorage] Retrieved: " + filePath + " (Size: " + size + " bytes)");
            return new GetObjectResult(Files.newInputStream(filePath), size);
        }
        return null;
    }

    @Override
    public HeadObjectResult headObject(String bucket, String key) throws Exception {
        Path filePath = rootDir.resolve(bucket).resolve(key);
        if (Files.exists(filePath)) {
            return new HeadObjectResult(Files.size(filePath), "1970-01-01T00:00:00.000Z");
        }
        return null;
    }

    @Override
    public StorageResult deleteObject(String bucket, String key) throws Exception {
        Path filePath = rootDir.resolve(bucket).resolve(key);
        Files.deleteIfExists(filePath);
        System.out.println("[LocalFileStorage] Deleted: " + filePath);
        return StorageResult.success();
    }

    @Override
    public List<String> listBuckets() throws Exception {
        throw new UnsupportedOperationException("Unimplemented method 'listBuckets'");
    }

    @Override
    public StorageResult createBucket(String bucket) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'createBucket'");
    }

    @Override
    public StorageResult deleteBucket(String bucket) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'deleteBucket'");
    }

    @Override
    public List<ObjectSummary> listObjects(String bucket, String prefix, int maxKeys) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'listObjects'");
    }

    @Override
    public boolean bucketExists(String bucket) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'bucketExists'");
    }

    @Override
    public String initiateMultipartUpload(String bucket, String key) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'initiateMultipartUpload'");
    }

    @Override
    public MultipartUploadResult uploadPart(String bucket, String key, String uploadId, int partNumber, InputStream data, long length)
            throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'uploadPart'");
    }

    @Override
    public MultipartUploadResult completeMultipartUpload(String bucket, String key, String uploadId, List<CompletedPart> parts)
            throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'completeMultipartUpload'");
    }

    @Override
    public MultipartUploadResult abortMultipartUpload(String bucket, String key, String uploadId) throws Exception {
        // TODO Auto-generated method stub
        throw new UnsupportedOperationException("Unimplemented method 'abortMultipartUpload'");
    }
}