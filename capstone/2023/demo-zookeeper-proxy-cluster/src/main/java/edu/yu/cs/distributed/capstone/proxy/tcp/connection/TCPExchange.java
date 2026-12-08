package edu.yu.cs.distributed.capstone.proxy.tcp.connection;

import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationPrinter;

import java.io.*;

public class TCPExchange implements Runnable {

    private final NotificationPrinter printer;
    private final InputStream in;
    private final OutputStream out;

    public TCPExchange(NotificationPrinter printer, InputStream in, OutputStream out) {
        this.printer = printer;
        this.in = in;
        this.out = out;
    }

    @Override
    public void run() {
        try {
            byte[] payload = in.readAllBytes();
            printer.print(payload);
            out.write(payload);
            out.flush();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }
}
