package edu.yu.capstone.demoClasses;

import java.io.File;
import com.github.kokorin.jaffree.ffmpeg.FFmpeg;
import com.github.kokorin.jaffree.ffmpeg.FFmpegResult;
import com.github.kokorin.jaffree.ffmpeg.UrlInput;
import com.github.kokorin.jaffree.ffmpeg.UrlOutput;
import edu.yu.capstone.v2metadata.PropertiesLoader;

import java.nio.file.Path;
import java.nio.file.Paths;

public class VideoTranscoderImpl implements VideoTranscoder {
    @Override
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

    @Override
    public void partitionVideo(File video, int partitionDuration) {
        Path videoPath = video.toPath();

        // Extracting file extension manually
        String fileName = videoPath.getFileName().toString();
        String extension = "";
        int i = fileName.lastIndexOf('.');
        if (i > 0) {
            extension = fileName.substring(i + 1);
        }

        // Use the current working directory if getParent() is null
        Path outputDir = videoPath.getParent() != null ? videoPath.getParent() : Paths.get("");
        String outputPattern = outputDir.resolve("segment_%03d." + extension).toString();

        FFmpegResult result = FFmpeg.atPath()
                .addInput(UrlInput.fromPath(videoPath))
                .addOutput(UrlOutput.toPath(Paths.get(outputPattern))
                        .addArguments("-f", "segment")
                        .addArguments("-segment_time", String.valueOf(partitionDuration))
                        .addArguments("-reset_timestamps", "1") // Reset timestamps to start from 0 for each segment
                        .addArguments("-c", "copy")) // Copy codecs to prevent re-encoding issues
                .execute();
    }

    // Method to transcode video with different bitrates and resolutions
    public void transcodeVideo(String resolution, String inputPath, String outputPath) {
        // Input and output paths for transcoding
//        String inputPath = "/home/lsnow/upload/input1.mp4";
//        String outputPath = "/home/lsnow/transcode/output.mp4";

        // Create directory if not exists
        File directory = new File("/home/lsnow/transcode/");
        if (!directory.exists()) {
            directory.mkdirs();
        }

        PropertiesLoader configLoader = new PropertiesLoader();

        // Get resolution and bitrate from properties file
        String resolutionValue = configLoader.getResolution(resolution);
        int bitrateValue = configLoader.getBitrate(resolution);
        String codecValue = configLoader.getCodec();
        String audioCodecValue = configLoader.getAudioCodec();
        String audioBitrateValue = configLoader.getAudioBitrate();
        String formatValue = configLoader.getFormat();
        String threadsValue = configLoader.getThreads();

        // Perform transcoding using FFmpeg
        FFmpeg.atPath()
                .addInput(UrlInput.fromPath(Paths.get(inputPath)))
                .addOutput(UrlOutput.toPath(Paths.get(outputPath))
                        .addArguments("-c:v", codecValue)
                        .addArguments("-vf", "scale=" + resolutionValue)
                        .addArguments("-b:v", bitrateValue + "k")
                        .addArguments("-c:a", audioCodecValue)
                        .addArguments("-b:a", audioBitrateValue + "k")
                        .addArguments("-f", formatValue)
                        .addArguments("-threads", threadsValue)
                )
                .execute();

        // Log success message
        System.out.println("Successfully transcoded " + inputPath + " to " + outputPath);

        // Delete input file after successful transcoding
        File inputFileToDelete = new File(inputPath);
        if (inputFileToDelete.delete()) {
            System.out.println("Deleted input file: " + inputPath);
        } else {
            System.err.println("Failed to delete input file: " + inputPath);
        }
    }

//    public static void main(String[] args) {
//        File videoFile = new File("input.mp4");
//        int keyFrameIntervalSeconds = 5; // For example, insert a keyframe every 5 seconds
//
//        VideoTranscoderImpl transcoder = new VideoTranscoderImpl();
////        transcoder.createKeyFrames(videoFile, keyFrameIntervalSeconds);
////
////        System.out.println("Keyframe insertion complete.");
////        int partitionDuration = 300; // For example, partition the video into 1-minute segments
////
////        transcoder.partitionVideo(videoFile, partitionDuration);
////        System.out.println("Video partitioning completed.");
//
////        example transcoding
//        String resolution = "720p";
//        String inputPath = "input.mp4";
//        String outputPath = "output.mp4";
//        transcoder.transcodeVideo(resolution, inputPath, outputPath);
//        System.out.println("Video transcoding completed.");
//    }
}