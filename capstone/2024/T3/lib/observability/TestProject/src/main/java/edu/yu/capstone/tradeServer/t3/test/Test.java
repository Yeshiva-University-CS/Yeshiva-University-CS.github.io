package edu.yu.capstone.tradeServer.t3.test;

import edu.yu.capstone.tradeServer.t3.observe.ProcessMonitor;

public class Test {
    
    public static void main(String[] args) {
        //get our proccess id
        String processId = Long.toString(ProcessHandle.current().pid());
        ProcessMonitor monitor = new ProcessMonitor(processId);
        
        // Starting the monitoring on a separate thread to keep the example simple
        new Thread(() -> {
            try {
                monitor.startMonitoring();
            } catch (Exception e) {
                e.printStackTrace();
            }
        }).start();
        
        System.out.println("Started monitoring process ID: " + processId);
        
        // Sleep for 10 seconds to allow the monitoring to run
        try {
            Thread.sleep(100000);
        } catch (InterruptedException e) {
            e.printStackTrace();
        }
    }
}
