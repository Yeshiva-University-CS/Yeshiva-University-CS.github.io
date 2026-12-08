package edu.yu.cs.distributest.network;

public enum PortDirection {
    INCOMING("--dport"),
    OUTGOING("--sport");
    private final String port;

    PortDirection(String port) {
        this.port = port;
    }

    @Override
    public String toString() {
        return port;
    }
}
