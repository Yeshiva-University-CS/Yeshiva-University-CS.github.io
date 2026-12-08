package edu.yu.parallel.Impl;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Callable;

import org.json.JSONArray;
import org.json.JSONObject;

import com.sun.net.httpserver.HttpExchange;

import edu.yu.parallel.BrokerService;
import edu.yu.parallel.Brokerage;
import edu.yu.parallel.Portfolio;
import edu.yu.parallel.Brokerage.InsufficientFundsException;
import edu.yu.parallel.Brokerage.InsufficientSharesException;

public class BrokerServiceImpl implements BrokerService {
    private final Brokerage brokerage;

    public BrokerServiceImpl(Brokerage brokerage) {
        this.brokerage = brokerage;
    }

    @Override
    public void handleGetPrices(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "GET", () -> {
            var prices = brokerage.getStockPrices();
            return new Result(HttpURLConnection.HTTP_OK,
                    new JSONObject(prices).toString());
        });
    }

    @Override
    public void handleRegisterClient(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "POST", () -> {
            var params = parseQueryParameters(exchange.getRequestURI().getQuery());

            assertParameter(params, "clientId");
            assertParameter(params, "funds");

            String clientId = params.get("clientId");
            double funds = Double.parseDouble(params.get("funds"));

            var portfolio = brokerage.registerClient(clientId, funds);

            return new Result(HttpURLConnection.HTTP_OK,
                    portfolioToJSON(portfolio).toString());
        });
    }

    @Override
    public void handleGetPortfolio(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "GET", () -> {
            var params = parseQueryParameters(exchange.getRequestURI().getQuery());

            assertParameter(params, "clientId");

            String clientId = params.get("clientId");

            return new Result(HttpURLConnection.HTTP_OK,
                    portfolioToJSON(brokerage.getClientPortfolio(clientId)).toString());
        });
    }

    @Override
    public void handleGetMarketValue(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "GET", () -> {
            var params = parseQueryParameters(exchange.getRequestURI().getQuery());

            assertParameter(params, "clientId");

            String clientId = params.get("clientId");

            var prices = brokerage.getStockPrices();
            var portfolio = brokerage.getClientPortfolio(clientId);

            double marketValue = portfolio.getBalance();
            for (var entry : portfolio.getStockPositions().entrySet()) {
                String symbol = entry.getKey();
                int shares = entry.getValue();
                double price = prices.get(symbol);
                marketValue += shares * price;
            }

            marketValue = Math.round(marketValue * 100D) / 100D;
            return new Result(HttpURLConnection.HTTP_OK,
                    new JSONObject().put("marketvalue", marketValue).toString());
        });
    }

    @Override
    public void handleBuyRequest(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "POST", () -> {
            var params = parseQueryParameters(exchange.getRequestURI().getQuery());

            assertParameter(params, "clientId");
            assertParameter(params, "symbol");
            assertParameter(params, "shares");

            String clientId = params.get("clientId");
            String symbol = params.get("symbol");
            int shares = Integer.parseInt(params.get("shares"));

            try {
                return new Result(HttpURLConnection.HTTP_OK,
                        portfolioToJSON(brokerage.buyShares(clientId, symbol, shares)).toString());
            } catch (InsufficientFundsException e) {
                return new Result(HttpURLConnection.HTTP_BAD_REQUEST,
                        new JSONObject().put("message", "Insufficient client funds").toString());
            } catch (InsufficientSharesException e) {
                return new Result(HttpURLConnection.HTTP_BAD_REQUEST,
                        new JSONObject().put("message", "Insufficient outstanding shares").toString());
            }
        });
    }

    @Override
    public void handleSellRequest(HttpExchange exchange) throws IOException {
        outerHttpHandler(exchange, "POST", () -> {
            var params = parseQueryParameters(exchange.getRequestURI().getQuery());

            assertParameter(params, "clientId");
            assertParameter(params, "symbol");
            assertParameter(params, "shares");

            String clientId = params.get("clientId");
            String symbol = params.get("symbol");
            int shares = Integer.parseInt(params.get("shares"));

            try {
                return new Result(HttpURLConnection.HTTP_OK,
                        portfolioToJSON(brokerage.sellShares(clientId, symbol, shares)).toString());
            } catch (InsufficientSharesException e) {
                return new Result(HttpURLConnection.HTTP_BAD_REQUEST,
                        new JSONObject().put("message", "Insufficient client shares").toString());
            }
        });
    }

    /**
     * Wrappper handler that handles exceptions and sends the response
     * 
     * @param exchange
     * @param method
     * @param handler
     * @throws IOException
     */
    private void outerHttpHandler(HttpExchange exchange, String method, Callable<Result> handler) throws IOException {
        int responseCode;
        String response;

        // Check for the expected request method
        if (!exchange.getRequestMethod().equalsIgnoreCase(method)) {
            response = "Method Not Allowed";
            responseCode = HttpURLConnection.HTTP_BAD_METHOD;
            response = new JSONObject().put("message", "Method not allowed").toString();
        } else {
            try {
                var result = handler.call();
                responseCode = result.responseCode;
                response = result.response;
            } catch (IllegalArgumentException e) {
                responseCode = HttpURLConnection.HTTP_BAD_REQUEST;
                response = this.exceptionToJSON(e).toString();
            } catch (Exception e) {
                responseCode = HttpURLConnection.HTTP_INTERNAL_ERROR;
                response = this.exceptionToJSON(e).toString();
            }
        }

        exchange.getResponseHeaders().add("Content-Type", "application/json");
        exchange.sendResponseHeaders(responseCode, response.length());
        exchange.getResponseBody().write(response.getBytes());
        exchange.close();
    }

    private Map<String, String> parseQueryParameters(String query) {
        if (query == null)
            return Collections.emptyMap();

        Map<String, String> result = new HashMap<>();
        for (String param : query.split("&")) {
            String[] pair = param.split("=");
            if (pair.length > 1) {
                result.put(pair[0], pair[1]);
            } else {
                result.put(pair[0], "");
            }
        }
        return result;
    }

    private JSONObject exceptionToJSON(Exception e) {
        JSONObject mainJson = new JSONObject();
        mainJson.put("type", e.getClass().getSimpleName());
        mainJson.put("message", e.getMessage());

        JSONArray stackTraceArray = new JSONArray();
        for (StackTraceElement element : e.getStackTrace()) {
            stackTraceArray.put(element.toString());
        }

        mainJson.put("stacktrace", stackTraceArray);

        return mainJson;
    }

    public JSONObject portfolioToJSON(Portfolio portfolio) {
        // Create the main JSONObject and populate it
        JSONObject mainJson = new JSONObject();
        mainJson.put("clientId", portfolio.getClientId());
        mainJson.put("accountBalance", portfolio.getBalance());
        mainJson.put("stockPositions", new JSONObject(portfolio.getStockPositions()));

        return mainJson;
    }

    private void assertParameter(Map<String, String> params, String key) {
        if (!params.containsKey(key)) {
            throw new IllegalArgumentException(String.format("%s is required", key));
        }
    }

    private class Result {
        public int responseCode;
        public String response;

        public Result(int responseCode, String response) {
            this.responseCode = responseCode;
            this.response = response;
        }
    }
}
