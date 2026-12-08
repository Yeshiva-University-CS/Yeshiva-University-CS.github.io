package edu.yu.cs.distributest.network;

public enum Protocol {
    TCP("tcp"),
    UDP("udp");
    private final String protocol;

    Protocol(String protocol) {
        this.protocol = protocol;
    }

    @Override
    public String toString() {
        return protocol;
    }
}
