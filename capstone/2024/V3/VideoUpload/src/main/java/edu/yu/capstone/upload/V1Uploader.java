package edu.yu.capstone.upload;

import com.amazonaws.client.builder.AwsClientBuilder;
import com.amazonaws.services.s3.AmazonS3;
import com.amazonaws.services.s3.AmazonS3ClientBuilder;
import edu.yu.capstone.frontend.VideoList;
import edu.yu.capstone.videoCalculations.PartitionCalculator;
import edu.yu.capstone.videoCalculations.VideoInfo;
import edu.yu.capstone.videoCalculations.VideoInfoImpl;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;

import java.io.*;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

public class V1Uploader implements Runnable {
    private static final String BASE_URL = "http://192.168.1.9:8080"; // Base URL of the API
    final static String ENDPOINT = System.getenv("AWS_ENDPOINT");
    private VideoSplitter splitter = new VideoSplitter();
    private final int partitionSize = 25; //in megabytes
    private final String[] resolutions = {"480p", "720p", "1080p"};
    private final String myBucket = System.getenv("AWS_PULL_BUCKET");
    private final String pushBucket = System.getenv("AWS_PUSH_BUCKET");
    private int jobNum = 0;
    private final BlockingQueue<String> videoQueue;
    AmazonS3 s3Client;
    private final int duration;
    RestTemplate restTemplate = new RestTemplate(); // Create a RestTemplate instance



    public V1Uploader (LinkedBlockingQueue<String> videoQueue){
        s3Client = AmazonS3ClientBuilder.standard()
                .withEndpointConfiguration(new AwsClientBuilder.EndpointConfiguration(ENDPOINT, ""))
                .build();
        this.videoQueue = videoQueue;
        duration = Integer.parseInt(System.getenv("SEGMENT_DURATION"));
    }
    @Override
    public void run(){
        while (true){
            try {
                String videoFile = videoQueue.poll(30, TimeUnit.SECONDS);
                if(videoFile != null){
                    System.out.println("uploading video...");
                    upload(new File(videoFile),6);
                }
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
        }
    }


//    public static void main(String[] args) throws IOException {
//        V1Uploader test = new V1Uploader();
////        test.upload(new File("VideoUpload/DraftDay.mp4"), 4);
//        test.upload(new File(System.getenv("VIDEO_PATH")),4);
//    }

    public void upload(File video, int segmentDuration) {
        // Get directory path without extension
        String directory = removeExtension(video.getAbsolutePath());
        System.out.println(directory);

        // Move video to new folder
//        File newVideo = (video);
        File newVideo = moveVideoToNewFolder(video);
        String filePath = removeExtension(video.getPath()) + "/";
        // Create VideoInfo, PartitionCalculator, and TaskGenerator instances
        VideoInfo videoInfo = new VideoInfoImpl();
        PartitionCalculator calculator = new PartitionCalculator(videoInfo.getVideoBitrate(newVideo),
                videoInfo.getVideoLength(newVideo),
                segmentDuration,
                partitionSize);
        System.out.println();

        // Create and start TaskGenerators for each resolution
        Thread[] threads = new Thread[resolutions.length];
        BlockingQueue<String>[] queues = new LinkedBlockingQueue[resolutions.length];
        String videoName = removeExtension(video.getName());
        AtomicInteger taskId = new AtomicInteger();

        // Partition the video
        splitter.createKeyFrames(newVideo,segmentDuration);
        splitter.partitionVideo(newVideo, segmentDuration);
        System.out.println("VIDEO PARTITIONED");
        System.out.println(calculator);
        Set<String> partitionSet = new HashSet<>();
        int lastSeg = calculator.numberOfSegments();
        //debug
//        for (int i = 0; i < 1; i++) {
        for (int i = 0; i < resolutions.length; i++) {
            queues[i] = new LinkedBlockingQueue<>();
            TaskGenerator taskGenerator = new TaskGenerator(calculator, UUID.randomUUID().toString(), UUID.randomUUID().toString(), myBucket, pushBucket, resolutions[i], queues[i],partitionSet, directory);
            threads[i] = new Thread(taskGenerator);
            threads[i].start();
        }

        try {
            for (int i = 0; i < calculator.numberOfPartitions(); i++) {
//                String zipFileDirectory = newVideo.getAbsolutePath().replaceFirst("[.][^.]+$", "");
                String zipFilePath = directory + "/partition" + i + ".zip";
                FileOutputStream fos = new FileOutputStream(zipFilePath);
                ZipOutputStream zipOutputStream = new ZipOutputStream(fos);
                int num = (calculator.segmentsPerPartition()*i);
                for (int k = 0; k < calculator.segmentsPerPartition(); k++) {
                    String name = String.format("segment_%03d", (k+num));
                    String fileExtension = newVideo.getName().substring(newVideo.getName().lastIndexOf("."));
                    File videoSeg = new File(newVideo.getParentFile(), name + fileExtension);
                    if(!videoSeg.exists()){
                        lastSeg = k;
                        break;
                    }
                    addFileToZip(videoSeg, zipOutputStream);
                    addFileToQueues(name, queues);
                    //FIXME must delete video segments somehow
//                    if(!videoSeg.delete())
//                        System.out.println(videoSeg.getName() + " did not delete properly");
                }
                // Close ZIP output stream
                zipOutputStream.close();
                fos.close();

                // Upload ZIP file to S3
                File zipFile = new File(zipFilePath);
//                String manifestFilePath = videoName + "/partition" + i + "/";
                String manifestFilePath = videoName + "/";

                // Put upload logic here
                 putObject(s3Client,removeExtension(video.getName()) + "-Partition" + i +".zip", zipFile,myBucket);
//                 addFileToQueues("Partition" + i,queues);
                partitionSet.add("Partition" + i);
//                System.out.println("ZIP file created successfully: " + zipFilePath);

                // Delete ZIP file after upload

//                if (!zipFile.delete()) {
//                    System.err.println("Failed to delete the ZIP file.");
//                } else {
////                    System.out.println("ZIP file deleted successfully");
//                }
            }
            splitter.generateMasterManifest(filePath);
            for (String resolution : resolutions) {
                splitter.updateManifest(filePath+"manifest.m3u8", resolution, filePath);
                    putObject(s3Client, removeExtension(video.getName())+"-"+resolution+".m3u8",new File(filePath + resolution +".m3u8"),pushBucket);
            }
            putObject(s3Client, removeExtension(video.getName()) +"-master_playlist.m3u8",new File(directory+"/master_playlist.m3u8"),pushBucket);
            try {
                testAddVideoToList(restTemplate, removeExtension(video.getName()));
            } catch (Exception e){}
            addFileToQueues("LAST_SEGMENT " + lastSeg,queues);
            jobNum++;
            Runnable directoryDeleter = new DirectoryDeleter(new File(directory));
            Thread thread = new Thread(directoryDeleter);
            thread.start();

        } catch (IOException e) {
            e.printStackTrace();
        }
    }

    private void addFileToQueues(String filename, BlockingQueue<String>[] queues) {
//        queues[0].offer(filename);
        for (BlockingQueue<String> queue : queues) {
            queue.offer(filename);
        }
    }

    private static void testAddVideoToList(RestTemplate restTemplate, String videoName) {

        // Create a MultiValueMap to hold request parameters
        MultiValueMap<String, String> requestBody = new LinkedMultiValueMap<>();
        requestBody.add("videoName", videoName);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_FORM_URLENCODED);

        // Create a HttpEntity with request body and headers
        HttpEntity<MultiValueMap<String, String>> requestEntity = new HttpEntity<>(requestBody, headers);

        // Send POST request with the HttpEntity
        ResponseEntity<VideoList> responseEntity = restTemplate.postForEntity(BASE_URL + "/video/addVideo", requestEntity, VideoList.class);
        VideoList addedVideo = responseEntity.getBody();
        System.out.println("Added Video: " + addedVideo);
    }

    private File moveVideoToNewFolder(File videoFile) {
        // Get the parent directory of the video file
        File parentDirectory = videoFile.getParentFile();

        // Get the name of the video file without extension
        String videoName = videoFile.getName().replaceFirst("[.][^.]+$", ""); // Remove extension

        // Create a new directory with the video name
        File newDirectory = new File(parentDirectory, videoName);
        // Create the directory if it doesn't exist
        if (!newDirectory.exists()) {
            newDirectory.mkdirs();
        }

        // Construct the destination file path
        File destinationFile = new File(newDirectory, videoFile.getName());

        try {
            // Move the video file to the new directory
            boolean success = videoFile.renameTo(destinationFile);
            if (success) {
                System.out.println("Video moved successfully to: " + destinationFile.getAbsolutePath());
                return destinationFile;
            } else {
                System.err.println("Failed to move the video file.");
            }
        } catch (SecurityException e) {
            System.err.println("Security exception occurred: " + e.getMessage());
        }
        return null;
    }

    private void addFileToZip(File file, ZipOutputStream zipOutputStream) throws IOException {
        zipOutputStream.putNextEntry(new ZipEntry(file.getName()));

        FileInputStream fis = new FileInputStream(file);
        byte[] buffer = new byte[1024];
        int length;
        while ((length = fis.read(buffer)) != -1) {
            zipOutputStream.write(buffer, 0, length);
        }

        zipOutputStream.closeEntry();
        fis.close();
    }

    private String removeExtension(String filename) {
        return filename.replaceFirst("[.][^.]+$", "");
    }

    private static void putObject(AmazonS3 s3Client,String filename, File file, String bucket) {
        try{
            s3Client.putObject(bucket, filename, file);
        } catch (Exception e){

        }

    }

    private static void getObject(AmazonS3 s3Client) throws IOException {
        var o = s3Client.getObject("my-bucket", "my-png");

        o.getObjectContent().transferTo(new FileOutputStream("new_image.png"));
    }


}
