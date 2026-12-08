package edu.yu.cs.distributest.api;

public interface Destination {
    byte[] getPayload();
    String getHost();
    int getPort();
}
