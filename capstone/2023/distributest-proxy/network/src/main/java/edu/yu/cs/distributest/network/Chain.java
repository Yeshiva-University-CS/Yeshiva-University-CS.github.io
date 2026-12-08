package edu.yu.cs.distributest.network;

public enum Chain {
    INPUT("INPUT"),
    OUTPUT("OUTPUT"),
    FORWARD("FORWARD"),
    PREROUTING("PREROUTING"),
    POSTROUTING("POSTROUTING");

    private final String chain;

    Chain(String chain) {
        this.chain = chain;
    }

    @Override
    public String toString() {
        return chain;
    }
}
