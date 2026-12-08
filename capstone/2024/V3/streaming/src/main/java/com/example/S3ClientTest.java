package com.example;

import com.amazonaws.client.builder.AwsClientBuilder;
import com.amazonaws.services.s3.AmazonS3;
import com.amazonaws.services.s3.AmazonS3ClientBuilder;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

public class S3ClientTest {

    final static String ENDPOINT = "http://127.0.0.1:4700";



    public static void main(String[] args) throws IOException {

        AmazonS3 s3Client = AmazonS3ClientBuilder.standard()
                .withEndpointConfiguration(new AwsClientBuilder.EndpointConfiguration(ENDPOINT, ""))
                .build();

       // putObject(s3Client);

        System.out.println("Press any key to continue");
        System.in.read();

        getObject(s3Client);
    }


    private static void putObject(AmazonS3 s3Client) {
        File file = new File("src/main/resources/example hls files/Test1/master_playlist.m3u8");
        if (!file.exists()) {
            try {
                throw new IOException("File does not exist: " );
            } catch (IOException e) {
                // TODO Auto-generated catch block
                System.err.println("fuck me");
            }
        }
        s3Client.putObject("my-bucket", "my-png", file);
    }

    private static void getObject(AmazonS3 s3Client) throws IOException {
        var o = s3Client.getObject("my-bucket", "my-png");
        System.err.println(s3Client.doesObjectExist("my-bucket", "my-png"));
        System.err.println("hereer");
        //new File("my-png");
        o.getObjectContent().transferTo(new FileOutputStream("new_image.txt"));
    }

}


