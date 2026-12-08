package edu.yu.capstone.v2metadata;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

public class PropertiesLoader {
    private Properties properties;

    public PropertiesLoader() {
        properties = new Properties();
        try (InputStream inputStream = getClass().getResourceAsStream("/config.properties")) {
            properties.load(inputStream);
        } catch (IOException e) {
            e.printStackTrace();
        }
    }

    public String getResolution(String quality) {
        return properties.getProperty(quality + ".resolution");
    }

    public int getBitrate(String quality) {
        return Integer.parseInt(properties.getProperty(quality + ".bitrate"));
    }

    public String getAccessKey(){
        return properties.getProperty("accessKey");
    }
    public String getSecretKey(){
        return properties.getProperty("secretKey");
    }
    public String getCodec(){
        return properties.getProperty("codec");
    }
    public String getAudioCodec(){
        return properties.getProperty("audioCodec");
    }
    public String getAudioBitrate(){
        return properties.getProperty("audioBitrate");
    }

    public String getFormat(){
        return properties.getProperty("format");
    }

    public String getRabbitHost(){
        return properties.getProperty("rabbitHost");
    }
    public String getRabbitPort(){
        return properties.getProperty("rabbitPort");
    }
    public String getRabbitUsername(){
        return properties.getProperty("rabbitUsername");
    }
    public String getRabbitPassword(){
        return properties.getProperty("rabbitPassword");
    }
    public String getThreads(){
        return properties.getProperty("threadCount");
    }

//    public static void main(String[] args) {
//        PropertiesLoader configLoader = new PropertiesLoader();
//
//        // Example usage
//        String resolution720p = configLoader.getResolution("720p");
//        int bitrate720p = configLoader.getBitrate("720p");
//
//        System.out.println("720p Resolution: " + resolution720p);
//        System.out.println("720p Bitrate: " + bitrate720p + " Kbps");
//    }
}