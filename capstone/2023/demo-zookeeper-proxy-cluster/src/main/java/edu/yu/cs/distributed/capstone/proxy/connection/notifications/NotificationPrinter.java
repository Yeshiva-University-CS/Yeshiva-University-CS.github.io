package edu.yu.cs.distributed.capstone.proxy.connection.notifications;

public abstract class NotificationPrinter {
    public void print(byte[] payload){
        if(payload.length == 0){
            System.out.println("Empty Notification");
            return;
        }
        System.out.println("Notification:");
    }
}
