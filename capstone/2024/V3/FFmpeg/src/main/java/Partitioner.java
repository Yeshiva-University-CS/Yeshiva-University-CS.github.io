import com.github.kokorin.jaffree.StreamType;
import com.github.kokorin.jaffree.ffmpeg.FFmpeg;
import com.github.kokorin.jaffree.ffmpeg.UrlInput;
import com.github.kokorin.jaffree.ffmpeg.UrlOutput;

import java.nio.file.Paths;

public class Partitioner {

    public static void main(String[] args) {
        String ffmpegPath = "/usr/local/Cellar/ffmpeg/6.1.1_4/bin/"; // Path to your FFmpeg binary //path for mac (replace version if necessary
//        String inputVideoFile = "/Users/gadi/YUCS/V3/FFmpeg/GadiPianoSixAndHalfMinute.mp4"; // Path to your input video file //use full path
        String inputVideoFile = "GadiPianoSixAndHalfMinute.mp4"; // Path to your input video file //use full path
        String outputDirectory = "test_directory/"; // Directory to save partitioned video files

        partitionVideo(ffmpegPath, inputVideoFile, outputDirectory);
    }

    public static void partitionVideo(String ffmpegPath, String inputVideoFile, String outputDirectory) {
//        FFmpeg.atPath(Paths.get(ffmpegPath))
        FFmpeg.atPath()
                .addInput(UrlInput.fromPath(Paths.get(inputVideoFile)))
                .addOutput(UrlOutput.toPath(Paths.get(Paths.get(outputDirectory) + "/output%d.mp4"))
                        .addArguments("-c", "copy") // Copy codec
                        .addArguments("-map", "0")
                        .addArguments("-f", "segment")
                        .addArguments("-segment_time", "60")) // Segment time of 60 seconds
                .execute();
    }
}
