package edu.yu.capstone.upload;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;

import com.github.kokorin.jaffree.ffmpeg.FFmpeg;
import com.github.kokorin.jaffree.ffmpeg.FFmpegResult;
import com.github.kokorin.jaffree.ffmpeg.UrlInput;
import com.github.kokorin.jaffree.ffmpeg.UrlOutput;

import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

public class VideoSplitter {
    public void createKeyFrames(File video, int seconds) {
        Path videoPath = video.toPath();
        // Use the current directory if getParent() is null
        Path outputDirectory = videoPath.getParent() != null ? videoPath.getParent() : Paths.get("");
        Path outputPath = outputDirectory.resolve("keyframed_" + videoPath.getFileName().toString());

        // Building the expression for key frame placement
        String keyFrameExpression = "expr:gte(t,n_forced*" + seconds + ")";

        FFmpegResult result = FFmpeg.atPath()
                .addInput(com.github.kokorin.jaffree.ffmpeg.UrlInput.fromPath(videoPath))
                .addOutput(com.github.kokorin.jaffree.ffmpeg.UrlOutput.toPath(outputPath)
                        // Specifying video codec and key frame interval via addArguments
                        .addArguments("-c:v", "libx264") // specifying the video codec
                        .addArguments("-force_key_frames", keyFrameExpression))
                .execute();
    }
    public void partitionVideo(File video, int partitionDuration) {
        Path videoPath = video.toPath();

        // Extracting file extension manually
        String fileName = videoPath.getFileName().toString();
        String extension = "";
        int i = fileName.lastIndexOf('.');
        if (i > 0) {
            extension = fileName.substring(i + 1);
        }
        String keyFrameExpression = "expr:gte(t,n_forced*" + partitionDuration + ")";
        // Use the current working directory if getParent() is null
        Path outputDir = videoPath.getParent() != null ? videoPath.getParent() : Paths.get("");
        String outputPattern = outputDir.resolve("segment_%03d." + extension).toString();

        // Specify the path for the manifest file
        String manifestFileName = "manifest.m3u8"; // Example for an HLS playlist
        Path manifestFilePath = outputDir.resolve(manifestFileName);
        FFmpegResult result = FFmpeg.atPath()
                .addInput(UrlInput.fromPath(videoPath))
                .addOutput(UrlOutput.toPath(Paths.get(outputPattern))
                        .addArguments("-f", "segment")
                        .addArguments("-c:v", "libx264")
                        .addArguments("-preset", "ultrafast")  // Using a faster preset
                        .addArguments("-crf", "28")           // Adjusting CRF for speed
                        .addArguments("-threads", "4")        // Utilize more CPU cores
                        .addArguments("-x264-params", "keyint=150:scenecut=0")
                        .addArguments("-c:a", "copy")         // Avoid re-encoding audio
                        .addArguments("-segment_time", String.valueOf(partitionDuration))
                        .addArguments("-reset_timestamps", "1")
                        .addArguments("-segment_list", manifestFilePath.toString())
                        .addArguments("-segment_list_type", "m3u8"))
                .execute();

        //version that creates inconsistent partitions
//        FFmpegResult result = FFmpeg.atPath()
//                .addInput(UrlInput.fromPath(videoPath))
//                .addOutput(UrlOutput.toPath(Paths.get(outputPattern))
//                        .addArguments("-f", "segment")
//                        .addArguments("-segment_time", String.valueOf(partitionDuration))
//                        .addArguments("-reset_timestamps", "1") // Reset timestamps for each segment
//                        .addArguments("-c", "copy")) // Copy codecs to prevent re-encoding
//                .addArguments("-segment_list", manifestFilePath.toString())
//                .addArguments("-segment_list_type", "m3u8") // Specify the playlist type
//                .execute();

    }

    public void updateManifest(String inputManifestFile, String newFilePath, String folderPath) {
        try (BufferedReader reader = new BufferedReader(new FileReader(inputManifestFile));
             BufferedWriter writer = new BufferedWriter(new FileWriter(folderPath + newFilePath + ".m3u8"))) {

            String line;
            while ((line = reader.readLine()) != null) {
                if (line.startsWith("segment")) {
                    // Extract segment file name
                    String[] parts = line.split(",");
                    String segmentFileName = parts[0].trim();
                    String withoutext = segmentFileName.substring(0, segmentFileName.indexOf("."));
                    // Replace segment file name with new file path and change extension to .hls
                    String newLine = newFilePath +"/" + withoutext + ".ts";
                    writer.write(newLine);
                    writer.newLine();
                } else {
                    // Copy non-segment lines as is
                    writer.write(line);
                    writer.newLine();
                }
            }
        } catch (IOException e) {
            // TODO Auto-generated catch block
            e.printStackTrace();
        }
    }

    public  void generateMasterManifest(String outputDirectory) {
        String outputPath = outputDirectory + "master_playlist.m3u8";
        try {
            FileWriter writer = new FileWriter(outputPath);

            // Write the header
            writer.write("#EXTM3U\n");
            writer.write("#EXT-X-VERSION:3\n");
            writer.write("#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=854x480\n");
            writer.write("480p.m3u8\n");
            writer.write("#EXT-X-STREAM-INF:BANDWIDTH=1400000,RESOLUTION=1280x720\n");
            writer.write("720p.m3u8\n");
            writer.write("#EXT-X-STREAM-INF:BANDWIDTH=2800000,RESOLUTION=1920x1080\n");
            writer.write("1080p.m3u8\n");

            writer.close();
            System.out.println("Master HLS manifest file generated successfully.");
        } catch (IOException e) {
            System.err.println("Error writing to file: " + e.getMessage());
        }
    }

    public static void main(String[] args) {
        VideoSplitter transcoder = new VideoSplitter();
        String folderPath = "streaming/src/main/resources/example hls files/test2/";
        String filePath = folderPath + "Test2.mp4";

        transcoder.partitionVideo(new File(filePath), 6);
        transcoder.generateMasterManifest(folderPath);
        List<String> resolutions  = new ArrayList<>();
        resolutions.add("480p");
        resolutions.add("720p");
        resolutions.add("1080p");
        for (String resolution : resolutions) {
            transcoder.updateManifest(folderPath+"manifest.m3u8", resolution, folderPath);
        }
    }

}