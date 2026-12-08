package edu.yu.cs;

import edu.yu.cs.distributest.api.DTInetMessage;
import edu.yu.cs.distributest.api.DTMessage;
import edu.yu.cs.distributest.api.InetDestination;
import edu.yu.cs.distributest.api.ZkState;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.*;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;

public class EchoServer {

    private static final Logger logger = LogManager.getLogger(EchoServer.class);
    private static int counter = 1;
    public static void main(String[]args){
        String host = System.getenv("HOST");
        int port = Integer.parseInt(System.getenv("PORT"));
        String role = System.getenv("ROLE");

        switch (role){
            case "SERVER":
                startServer(host, port);
                break;
            case "CLIENT":
                sendMessages(host, port);
                break;
        }
    }

    private static void sendMessages(String host, int port) {
        while(true){
            try {
                logger.info("Connecting to server host={}, port={}", host, port);
                Socket socket = new Socket(host, port);
                InputStream in = socket.getInputStream();
                OutputStream out = socket.getOutputStream();

                String payload = "client message "+counter++;

                DTMessage message = new DTInetMessage(
                        new InetDestination(host, port),
                        new ZkState(ZkState.ServerState.LOOKING),
                        payload.getBytes()
                );

                out.write(message.getNetworkPayload());
                out.flush();

                // get the size of message
                byte[] lenBytes = in.readNBytes(4);
                ByteBuffer buffer = ByteBuffer.wrap(lenBytes);
                int len = buffer.getInt();

                // get message
                byte[] response = new byte[len];
                in.read(response);
                logger.info("Response: "+new DTInetMessage(response));

                out.close();
                in.close();
                socket.close();
            } catch (IOException e) {
                throw new RuntimeException(e);
            }
            sleep(20_000);
        }
    }

    private static void sleep(int n){
        try {
            Thread.sleep(n);
        }catch (InterruptedException e) {
        }
    }

    private static void startServer(String host, int port) {
        logger.info("host={}, port={}", host, port);
        try(ServerSocket serverSocket = new ServerSocket(port)){
            logger.info("Echo Server listening...");
            while(true) {
                Socket client = serverSocket.accept();
                logger.info("Received Connection From: {}", client);
                InputStream in = client.getInputStream();
                OutputStream out = client.getOutputStream();

                // get size of message
                byte[] lenBytes = in.readNBytes(4);
                ByteBuffer buffer = ByteBuffer.wrap(lenBytes);
                int len = buffer.getInt();

                //get message
                byte[] incomingPayload = new byte[len];
                in.read(incomingPayload);
                DTMessage incomingMsg = new DTInetMessage(incomingPayload);
                logger.info("Payload: {}", incomingMsg);

                DTMessage responseMsg = new DTInetMessage(
                        new InetDestination(
                                client.getInetAddress().getHostName(),
                                client.getPort()
                        ),
                        incomingMsg.getState(),
                        incomingMsg.getClientPayload()
                );
                logger.info("Responding with: {}", responseMsg);
                out.write(responseMsg.getNetworkPayload());
                out.flush();

                in.close();
                out.close();
                client.close();
            }

        }catch (IOException e){
            logger.warn("Could not connect to proxy's port");
            throw new RuntimeException(e);
        }
    }
}
