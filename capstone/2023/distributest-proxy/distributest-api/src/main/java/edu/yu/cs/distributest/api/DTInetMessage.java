package edu.yu.cs.distributest.api;

import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Objects;

public class DTInetMessage implements DTMessage{
    private final Destination destination;
    private final State state;
    private final byte[] clientPayload;

    public DTInetMessage(Destination destination, State state, byte[] clientPayload) {
        this.destination = destination;
        this.state = state;
        this.clientPayload = clientPayload;
    }

    public DTInetMessage(byte[] networkPayload) {
        ByteBuffer buffer = ByteBuffer.wrap(networkPayload);

        int dstLength = buffer.getInt();
        byte[] dstBytes = new byte[dstLength];
        buffer.get(dstBytes);

        int stateLength = buffer.getInt();
        byte[] stateBytes = new byte[stateLength];
        buffer.get(stateBytes);

        int clientPayloadLength = buffer.getInt();
        this.clientPayload = new byte[clientPayloadLength];
        buffer.get(this.clientPayload);

        this.destination = new InetDestination(dstBytes);
        this.state = new ZkState(stateBytes);
    }

    public Destination getDestination() {
        return destination;
    }

    public State getState() {
        return state;
    }

    public byte[] getClientPayload() {
        return clientPayload;
    }

    public byte[] getNetworkPayload(){
        byte[] dstBytes = destination.getPayload();
        byte[] stateBytes = state.getPayload();

        int totalLength = 4 + dstBytes.length +
                4 + stateBytes.length +
                4 + clientPayload.length;

        ByteBuffer buffer = ByteBuffer.allocate(totalLength + 4);
        buffer.putInt(totalLength);
        buffer.putInt(dstBytes.length);
        buffer.put(dstBytes);
        buffer.putInt(stateBytes.length);
        buffer.put(stateBytes);
        buffer.putInt(clientPayload.length);
        buffer.put(clientPayload);
        return buffer.array();
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        DTInetMessage message = (DTInetMessage) o;
        return Objects.equals(getDestination(), message.getDestination()) &&
                Objects.equals(getState(), message.getState()) &&
                Arrays.equals(getClientPayload(), message.getClientPayload());
    }

    @Override
    public int hashCode() {
        int result = Objects.hash(getDestination(), getState());
        result = 31 * result + Arrays.hashCode(getClientPayload());
        return result;
    }

    @Override
    public String toString() {
        return "\nMessage{" +
                "\n\tDest IP: " + destination +
                "\n\tState: " + state +
                "\n\tPayload: " + Arrays.toString(clientPayload) +
                "\n}";
    }
}
