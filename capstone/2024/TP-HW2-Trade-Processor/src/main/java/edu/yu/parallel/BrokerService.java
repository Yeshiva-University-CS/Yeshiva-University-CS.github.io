package edu.yu.parallel;

import java.io.IOException;

import com.sun.net.httpserver.HttpExchange;

public interface BrokerService {

    /**
     * Handle a request to get the current stock prices
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleGetPrices(HttpExchange exchange) throws IOException;

    /**
     * Handle a request to register a client
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleRegisterClient(HttpExchange exchange) throws IOException;

    /**
     * Handle a request to get a client's portfolio
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleGetPortfolio(HttpExchange exchange) throws IOException;

    /**
     * Handle a request to get the market value of a client's portfolio
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleGetMarketValue(HttpExchange exchange) throws IOException;

    /**
     * Handle a request to buy shares of a stock for a client
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleBuyRequest(HttpExchange exchange) throws IOException;

    /**
     * Handle a request to sell shares of a stock for a client
     * 
     * @param exchange the HttpExchange object
     * @throws IOException
     */
    void handleSellRequest(HttpExchange exchange) throws IOException;

}