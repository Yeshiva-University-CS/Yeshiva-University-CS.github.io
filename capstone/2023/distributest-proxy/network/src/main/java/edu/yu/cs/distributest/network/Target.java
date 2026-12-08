package edu.yu.cs.distributest.network;

public enum Target {
    ACCEPT("ACCEPT"),
    DROP("DROP"),
    QUEUE("QUEUE"),
    RETURN("RETURN"),

    /* OTHER */

    DNAT("DNAT"),
    MASQUERADE("MASQUERADE");

    private final String target;

    Target(String target) {
        this.target = target;
    }

    @Override
    public String toString() {
        return target;
    }
}
