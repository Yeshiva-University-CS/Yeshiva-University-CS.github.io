package edu.yu.cs.distributed.capstone.proxy.zookeeper;

import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationPrinter;

public class ZookeeperNotificationPrinter extends NotificationPrinter {
    @Override
    public void print(byte[] payload) {
        super.print(payload);
        ZookeeperNotification notification = new ZookeeperNotification(payload);
        System.out.println(notification);
    }
}
