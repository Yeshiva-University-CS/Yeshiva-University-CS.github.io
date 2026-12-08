package edu.yu.capstone.demoClasses;

import java.io.File;

public interface VideoTranscoder {
    public void createKeyFrames(File video, int seconds);

    public void partitionVideo(File video, int partitionDuration);

    public void transcodeVideo(String resolution, String inputPath, String outputPath);
}