import com.amazonaws.auth.AWSStaticCredentialsProvider;
import com.amazonaws.auth.BasicAWSCredentials;
import com.amazonaws.client.builder.AwsClientBuilder;
import com.amazonaws.services.s3.AmazonS3;
import com.amazonaws.services.s3.AmazonS3ClientBuilder;
import com.amazonaws.services.s3.model.PutObjectRequest;

import java.io.File;
import java.nio.file.Paths;

public class S3Uploader {

    private static final String ACCESS_KEY = "AKIAREDACTED";
    private static final String SECRET_KEY = "REDACTED";
    private static final String BUCKET_NAME = "testing1-gadi-polster";

    public static void main(String[] args) {
        String filePath = "1secVideo.mp4"; // Path to your partitioned video file
        String keyName = Paths.get(filePath).getFileName().toString();; // Object key name in S3

        uploadToS3(filePath, keyName);
    }

    public static void uploadToS3(String filePath, String keyName) {
        BasicAWSCredentials credentials = new BasicAWSCredentials(ACCESS_KEY, SECRET_KEY);

        AmazonS3 s3Client = AmazonS3ClientBuilder.standard()
                .withEndpointConfiguration(new AwsClientBuilder.EndpointConfiguration("s3.amazonaws.com", "us-east-2"))
                .withCredentials(new AWSStaticCredentialsProvider(credentials))
                .build();

        File file = new File(filePath);
        s3Client.putObject(new PutObjectRequest(BUCKET_NAME, keyName, file));
        System.out.println("File uploaded successfully to S3 bucket: " + BUCKET_NAME);
    }
}
