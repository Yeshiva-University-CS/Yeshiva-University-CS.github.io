package yu.cs.capstone.v1;

import com.amazonaws.auth.AWSStaticCredentialsProvider;
import com.amazonaws.auth.BasicAWSCredentials;
import com.amazonaws.client.builder.AwsClientBuilder;
import com.amazonaws.services.s3.AmazonS3;
import com.amazonaws.services.s3.AmazonS3ClientBuilder;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

public class Tester {

    private static final String ENDPOINT = "http://127.0.0.1:4700";

    public static void main(String[] args) throws IOException {

        AmazonS3 s3Client = AmazonS3ClientBuilder.standard()
                .withCredentials(new AWSStaticCredentialsProvider(new BasicAWSCredentials("", "")))
                .withEndpointConfiguration(new AwsClientBuilder.EndpointConfiguration(ENDPOINT, ""))
                .build();

        if (args.length > 3) {
            switch (args[0]) {
                case "put" -> putObject(s3Client, args[1], args[2], args[3]);
                case "get" -> getObject(s3Client, args[1], args[2], args[3]);
                default -> System.out.println("Invalid argument. Please use either 'put' or 'get'.");
            }
        } else {
            System.out.println("No arguments provided. Please use either 'put' or 'get'.");
        }
    }


    private static void putObject(AmazonS3 s3Client, String filePath, String bucketName, String key) {
        File file = new File(filePath);

        s3Client.putObject(bucketName, key, file);
    }

    private static void getObject(AmazonS3 s3Client, String bucketName, String key, String outputPath) throws IOException {
        var o = s3Client.getObject(bucketName, key);

        o.getObjectContent().transferTo(new FileOutputStream(outputPath));
    }

}