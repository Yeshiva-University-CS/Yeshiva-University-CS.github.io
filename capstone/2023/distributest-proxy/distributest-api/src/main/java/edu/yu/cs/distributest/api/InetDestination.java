package edu.yu.cs.distributest.api;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Objects;

public class InetDestination implements Destination{
    private final String host;
    private final int port;

    public InetDestination(String host, int port) {
        this.host = host;
        this.port = port;
    }

    public InetDestination(byte[] payload) {
        ByteBuffer buffer = ByteBuffer.wrap(payload);
        int hostLength = buffer.getInt();
        byte[] hostBytes = new byte[hostLength];
        buffer.get(hostBytes);
        this.host = new String(hostBytes, StandardCharsets.UTF_8);
        this.port = buffer.getInt();
    }

    public String getHost() {
        return host;
    }

    public int getPort() {
        return port;
    }

    public byte[] getPayload() {
        byte[] hostBytes = host.getBytes();
        int hostLength = hostBytes.length;
        int totalBytes = 4 + 4 + hostLength; // port (int) + hostname length (int) + host
        ByteBuffer buffer = ByteBuffer.allocate(totalBytes);
        buffer.putInt(hostLength);
        buffer.put(hostBytes);
        buffer.putInt(port);
        return buffer.array();
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        InetDestination that = (InetDestination) o;
        return port == that.port && Objects.equals(host, that.host);
    }

    @Override
    public int hashCode() {
        return Objects.hash(host, port);
    }

    @Override
    public String toString() {
        return host+":"+port;
    }
}
