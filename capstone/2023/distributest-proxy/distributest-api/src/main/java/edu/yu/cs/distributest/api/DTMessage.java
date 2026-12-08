package edu.yu.cs.distributest.api;

public interface DTMessage{
    Destination getDestination();
    State getState();
    byte[] getClientPayload();
    byte[] getNetworkPayload();
}
