package edu.yu.parallel.Impl;

import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicReference;

import edu.yu.parallel.Brokerage;
import edu.yu.parallel.Portfolio;
import edu.yu.parallel.Stock;
import edu.yu.parallel.StockPrices;

public class BrokerageImpl implements Brokerage {
    private final Map<String, AtomicReference<ClientHoldings>> allClientHoldings;
    private final Map<String, Integer> stockShares;
    private final StockPrices stockPrices;
    private final Map<String, Object> locks;

    /**
     * Constructor
     * 
     * @param stocks      list of Stock objects
     * @param stockPrices self-updating object with the current price of each stock
     */
    public BrokerageImpl(List<Stock> stocks, StockPrices stockPrices) {
        this.allClientHoldings = new ConcurrentHashMap<>();
        this.stockShares = new ConcurrentHashMap<>();
        this.stockPrices = stockPrices;

        // set the available shares for each stock
        for (var stock : stocks) {
            stockShares.put(stock.getSymbol(), stock.getShares());
        }

        // create lock objects for each stock
        this.locks = new HashMap<>();
        for (var symbol : stockShares.keySet()) {
            locks.put(symbol, new Object());
        }
    }

    @Override
    public Portfolio registerClient(String clientId, double initialBalance) {
        var clientHoldings = new ClientHoldings(initialBalance);
        var atomicReference = new AtomicReference<>(clientHoldings);
        var prevReference = allClientHoldings.putIfAbsent(clientId, atomicReference);

        if (prevReference != null) {
            throw new IllegalArgumentException("Client already registered");
        }

        return clientHoldings.createPortfolio(clientId);
    }

    @Override
    public Portfolio getClientPortfolio(String clientId) {
        // Get the client
        var clientHoldingsRef = allClientHoldings.get(clientId);
        if (clientHoldingsRef == null) {
            throw new IllegalArgumentException("Client not registered");
        }

        return clientHoldingsRef.get().createPortfolio(clientId);
    }

    @Override
    public Portfolio buyShares(String clientId, String symbol, int shares) {
        if (shares <= 0) {
            throw new IllegalArgumentException("Shares must be positive");
        }

        // Get the current price of the stock
        double price = stockPrices.getStockPrice(symbol);

        double cost = shares * price;

        var retVal = new AtomicReference<ClientHoldings>();

        allClientHoldings.compute(clientId, (key, atomicReference) -> {
            if (atomicReference == null) {
                throw new IllegalArgumentException("Client not registered");
            }

            // Lock on the stock symbol
            var lock = locks.get(symbol);

            synchronized (lock) {
                // Check if there are enough shares available
                int availableShares = stockShares.getOrDefault(symbol, 0);
                if (availableShares < shares) {
                    throw new InsufficientSharesException();
                }

                // Deduct shares
                stockShares.put(symbol, availableShares - shares);
                try {
                    ClientHoldings clientHoldings;
                    ClientHoldings newClientHoldings;
                    do {
                        clientHoldings = atomicReference.get();

                        if (clientHoldings.getAccountBalance() < cost) {
                            throw new InsufficientFundsException();
                        }

                        double newBalance = Math.round((clientHoldings.getAccountBalance() - cost) * 100D) / 100D;
                        var stockPositions = new HashMap<>(clientHoldings.getStockPositions());
                        stockPositions.merge(symbol, shares, Integer::sum);
                        newClientHoldings = new ClientHoldings(newBalance, stockPositions);

                    } while (!atomicReference.compareAndSet(clientHoldings, newClientHoldings));

                    retVal.set(newClientHoldings);

                } catch (InsufficientFundsException e) {
                    // Add shares back to the available shares
                    stockShares.merge(symbol, shares, Integer::sum);
                    throw e;
                }
            }
            return atomicReference;
        });
        return retVal.get().createPortfolio(clientId);
    }

    @Override
    public Portfolio sellShares(String clientId, String symbol, int shares) {
        if (shares <= 0) {
            throw new IllegalArgumentException("Shares must be positive");
        }

        // Get the current price of the stock
        double price = stockPrices.getStockPrice(symbol);

        double cost = shares * price;

        var retVal = new AtomicReference<ClientHoldings>();

        allClientHoldings.compute(clientId, (key, atomicReference) -> {
            if (atomicReference == null) {
                throw new IllegalArgumentException("Client not registered");
            }

            // Lock on the stock symbol
            var lock = locks.get(symbol);

            synchronized (lock) {
                // Check if there are enough shares available
                int availableShares = stockShares.getOrDefault(symbol, 0);

                // Deduct shares
                stockShares.put(symbol, availableShares + shares);
                try {
                    ClientHoldings clientHoldings;
                    ClientHoldings newClientHoldings;
                    do {
                        clientHoldings = atomicReference.get();

                        if (clientHoldings.getStockPosition(symbol) < shares) {
                            throw new InsufficientSharesException();
                        }

                        double newBalance = Math.round((clientHoldings.getAccountBalance() + cost) * 100D) / 100D;
                        var stockPositions = new HashMap<>(clientHoldings.getStockPositions());
                        stockPositions.merge(symbol, -shares, Integer::sum);
                        newClientHoldings = new ClientHoldings(newBalance, stockPositions);

                    } while (!atomicReference.compareAndSet(clientHoldings, newClientHoldings));

                    retVal.set(newClientHoldings);

                } catch (InsufficientSharesException e) {
                    // Remove the available shares
                    stockShares.merge(symbol, -shares, Integer::sum);
                    throw e;
                }
            }
            return atomicReference;
        });
        return retVal.get().createPortfolio(clientId);
    }

    @Override
    public Map<String, Double> getStockPrices() {
        return stockPrices.getStockPrices();
    }

    private class ClientHoldings {
        private final double accountBalance;
        private final Map<String, Integer> stockPositions;

        public ClientHoldings(double accountBalance) {
            this(accountBalance, Collections.emptyMap());
        }

        public ClientHoldings(double accountBalance, Map<String, Integer> stockPositions) {
            this.accountBalance = accountBalance;
            this.stockPositions = Collections.unmodifiableMap(stockPositions);
        }

        public double getAccountBalance() {
            return accountBalance;
        }

        public Map<String, Integer> getStockPositions() {
            return stockPositions;
        }

        public int getStockPosition(String symbol) {
            return stockPositions.getOrDefault(symbol, 0);
        }

        public Portfolio createPortfolio(String clientId) {
            return new PortfolioImpl(clientId, accountBalance, stockPositions);
        }
    }

}
