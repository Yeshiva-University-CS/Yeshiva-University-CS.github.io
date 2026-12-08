package edu.yu.cs.distributest.network;

public enum Table {
    FILTER("filter"),
    NAT("nat"),
    MANGLE("mangle");
    private final String table;

    Table(String table) {
        this.table = table;
    }

    @Override
    public String toString() {
        return table;
    }
}
