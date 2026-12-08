package edu.yu.capstone.upload;

import java.io.File;

import static java.lang.Thread.sleep;

public class DirectoryDeleter implements Runnable {
    private File directory;

    public DirectoryDeleter(File directory) {
        this.directory = directory;
    }

    @Override
    public void run() {
        try {
            sleep(300000);
        } catch (InterruptedException e) {
            throw new RuntimeException(e);
        }
        if (directory.isDirectory()) {
            // Delete files in the directory
            File[] files = directory.listFiles();
            if (files != null) {
                for (File file : files) {
                    if (file.isFile()) {
                        file.delete();
                        System.out.println("Deleted file: " + file.getName());
                    }
                }
            }

            // Delete the directory itself
            if (directory.delete()) {
                System.out.println("Deleted directory: " + directory.getAbsolutePath());
            } else {
                System.out.println("Failed to delete directory: " + directory.getAbsolutePath());
            }
        } else {
            System.out.println("Not a directory: " + directory.getAbsolutePath());
        }
    }

//    public static void main(String[] args) {
//        // Example usage
//        File directory = new File("/path/to/your/directory");
//        Runnable directoryDeleter = new DirectoryDeleter(directory);
//        Thread thread = new Thread(directoryDeleter);
//        thread.start();
//    }
}
