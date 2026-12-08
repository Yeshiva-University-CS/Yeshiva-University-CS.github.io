package edu.yu.cs.distributest.api;

public interface State {
    byte[] getPayload();
    IServerState getState();
    void setState(IServerState state);
    void setState(byte[] state);
}
