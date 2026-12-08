package edu.yu.capstone.upload;



import edu.yu.capstone.upload.RabbitMQProducer;
import edu.yu.capstone.v2metadata.Task;
import edu.yu.capstone.v2metadata.TaskStatus;
import edu.yu.capstone.v2metadata.TranscodingTask;
import edu.yu.capstone.videoCalculations.PartitionCalculator;

import java.io.File;
import java.io.IOException;
import java.util.*;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;

import static java.lang.Thread.sleep;

public class TaskGenerator implements Runnable {
    private final PartitionCalculator srcCalculator;
    PartitionCalculator calculator;
    private final String jobId;
    private final String srcBkt;
    private final String tgtBkt;
    private final String resolution;
    private final BlockingQueue<String> queue;
    private final int segmentSize; //in seconds
    private final int partitionSize = 25; //in megabytes
    private final String filePath;
    private String taskId;
    private int lastSeg;
    private int partition;
    private RabbitMQProducer producer;
    private boolean firstTime = true;
    Set<String> partitions;
    private int delay;

    public TaskGenerator(PartitionCalculator calculator, String jobId, String taskId, String srcBkt, String tgtBkt, String resolution, BlockingQueue<String> queue,Set<String> partitionSet, String filePath) {
//        this.producer = new RabbitMQProducer("video-upload");
        this.producer = new RabbitMQProducer(System.getenv("RABBITMQ_QUEUE_NAME"));
        this.srcCalculator = calculator;
        segmentSize = Integer.parseInt(System.getenv("SEGMENT_DURATION"));
        this.calculator = new PartitionCalculator(resToBitrate(resolution), srcCalculator.getVideoDuration(), segmentSize,partitionSize);
        System.out.println("{\nRESOLUTION: " + resolution + "\n" + this.calculator);
        this.srcBkt = srcBkt;
        this.tgtBkt = tgtBkt;
        this.resolution = resolution;
        this.queue = queue;
        this.jobId = jobId;
        this.filePath = filePath;
        this.taskId = taskId;
        lastSeg = this.calculator.segmentsPerPartition();
        this.partition = 0;
        this.partitions = partitionSet;
        delay = Integer.parseInt(System.getenv("TASK_DELAY"));

    }

    @Override
    public void run() {
        System.out.println(Thread.currentThread() + "started");
        try {
            // Wait until the correct number of segments are available
            while (true) {
                String seg = queue.poll(30, TimeUnit.SECONDS);
                if(seg == null) {
                    break;
                }else if(seg.startsWith("LAST_SEGMENT")) {

                    generateTask(true, Integer.parseInt(seg.split(" ")[1]));
                    System.out.println("");
                    break;
                }else if(areAllSegmentsAvailable(seg)){
                    generateTask(false,calculator.numberOfSegments());
                }
//                else if(arePartitionsAvailable()) {
//                    if (areAllSegmentsAvailable(seg)){
//                        generateTask();
//                    }
//                }
            }

        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        System.out.println(Thread.currentThread() + "finished");
    }

    private boolean arePartitionsAvailable(){
        int pnum = srcCalculator.getPartitionBySegment(lastSeg)-1;
        return partitions.contains("Partition" + pnum);
    }

    private boolean areAllSegmentsAvailable(String seg) {
        String segmentName = String.format("segment_%03d", lastSeg);
        if(segmentName.equals(seg)){
            lastSeg+= calculator.segmentsPerPartition();
            return true;
        } else {
            return false;
        }
    }

    public void generateTask(boolean incomplete, int incompleteSeg) {
            try {
                sleep(delay);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }

        File directory = new File(filePath);
        String partitionName = removeExtension(removeExtension(directory.getName()));
        int currentSeg = partition*calculator.segmentsPerPartition()-1;
        if(currentSeg < 0)
            currentSeg = 0;
        Map<String, String> segmentsToPartition = new HashMap<>();
        Set<String> sourcePartitions = new HashSet<>();
        int segments = calculator.numberOfSegments();
        if(incomplete){
            System.out.println("incomplete segment number" + incompleteSeg);
            segments = incompleteSeg-2;
        }
        for (int k = 0; k < calculator.segmentsPerPartition(); k++) {

            if(currentSeg > srcCalculator.numberOfSegments())
                break;
            String segName = String.format("segment_%03d", currentSeg);
//            System.out.println(segName + " in for loop");
//            File videoSeg = new File(directory, segName + ".mp4");
//            if(!videoSeg.exists()){
//                lastSeg = k;
//                break;
//            }
            if(k >= incompleteSeg && incomplete){
                break;
            }
            try {
//            if(currentSeg == 0) {
                segmentsToPartition.put(segName, partitionName + "-Partition" + (srcCalculator.getPartitionBySegment(currentSeg + 1) - 1));
                sourcePartitions.add("Partition" + (srcCalculator.getPartitionBySegment(currentSeg + 1) - 1));
//            }
            } catch (IllegalArgumentException e){
                break;
            }
//            else {
//                segmentsToPartition.put(segName, partitionName + "-Partition" + (srcCalculator.getPartitionBySegment(currentSeg) - 1));
//                sourcePartitions.add("Partition" + (srcCalculator.getPartitionBySegment(currentSeg) - 1));
//            }
            currentSeg++;
        }
        String tgtKey = partitionName + "-" + resolution + "-Partition" + partition;
        while(!partitions.containsAll(sourcePartitions) ){
            System.out.println("partitions contents:");
            printSet(partitions);
            System.out.println("source contents:");
            printSet(sourcePartitions);
            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
        }
        TranscodingTask task = new Task(jobId, UUID.randomUUID().toString(), segmentsToPartition, srcBkt, tgtBkt, resolution, tgtKey, TaskStatus.PENDING, 0);
//        System.out.println("sent Task with tgtKey " + tgtKey);
        partition++;
        System.out.println(task.toString());
        // publish task
        try {
            producer.publish(task);
        } catch (IOException | TimeoutException e) {
            throw new RuntimeException(e);
        }
    }

    private String removeExtension(String filename) {
        return filename.replaceFirst("[.][^.]+$", "");
    }

    private void printSet(Set<String> set){
        for (String s : set){
            System.out.println(s);
        }
    }

    private int resToBitrate(String res){
        switch (res){
            case "480p":
                return 1000;
            case "720p":
                return 2500;
            case "1080p":
                return 5000;
        }
        return -1;
    }
}