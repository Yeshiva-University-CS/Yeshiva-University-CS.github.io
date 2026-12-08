package edu.yu.parallel.Impl;

import java.util.Collections;
import java.util.Map;

import edu.yu.parallel.Portfolio;

final public class PortfolioImpl implements Portfolio {

    private final String clientId;
    private final double accountBalance;
    private final Map<String, Integer> stockPositions; // This is an immutable map

    public PortfolioImpl(String clientId, double accountBalance, Map<String, Integer> stockPositions) {
        this.clientId = clientId;
        this.accountBalance = accountBalance;
        this.stockPositions = Collections.unmodifiableMap(stockPositions);
    }

    @Override
    public String getClientId() {
        return clientId;
    }

    @Override
    public double getBalance() {
        return accountBalance;
    }

    @Override
    public Map<String, Integer> getStockPositions() {
        return stockPositions; // This is an immutable map
    }

}
