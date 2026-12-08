package edu.yu.parallel.Impl;

import edu.yu.parallel.Stock;

public class StockImpl implements Stock {
    private final String symbol;
    private final String name;
    private final double price;
    private final int shares;

    public StockImpl(String symbol, String name, double price, int shares) {
        this.symbol = symbol;
        this.name = name;
        this.price = price;
        this.shares = shares;
    }

    @Override
    public String getSymbol() {
        return symbol;
    }

    @Override
    public String getName() {
        return name;
    }

    @Override
    public int getShares() {
        return shares;
    }

    @Override
    public double getPrice() {
        return price;
    }

}
