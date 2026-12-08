package edu.yu.cs.distributest.api;


import java.nio.ByteBuffer;
import java.util.Arrays;

public class Test {
    public static void main(String[]args){
        DTMessage message = new DTInetMessage(
                new InetDestination("127.0.0.1", 9090),
                new ZkState(ZkState.ServerState.LOOKING),
                "Looking for a new leader".getBytes());

        System.out.println(message);

        byte[] networkPayload = message.getNetworkPayload();
        byte[] msg = Arrays.copyOfRange(networkPayload, 4, networkPayload.length);

        DTMessage response = new DTInetMessage(msg);

        System.out.println(response);
    }
}





