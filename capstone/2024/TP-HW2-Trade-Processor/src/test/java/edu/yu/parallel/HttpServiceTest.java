package edu.yu.parallel;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.MalformedURLException;
import java.net.URISyntaxException;
import java.net.URL;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.concurrent.TimeUnit;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.Nested;

import edu.yu.parallel.Impl.BrokerServiceImpl;
import edu.yu.parallel.Impl.BrokerageImpl;

@Timeout(value = 10, unit = TimeUnit.SECONDS)
public class HttpServiceTest {
    private static final Logger logger = LogManager.getLogger(FunctionalityTest.class);
    private static final String host = "localhost";
    private static final int port = 8025;

    private StockPrices stockPrices;
    private Brokerage brokerage;
    private TradeServer tradeServer;
    private HttpClient httpClient;

    private static HttpRequest request(String method, String endpoint)
            throws URISyntaxException, MalformedURLException {
        return HttpRequest.newBuilder()
                .uri(new URL("http://" + host + ":" + port + endpoint).toURI())
                .setHeader("Content-type", "text/json")
                .method(method, BodyPublishers.noBody())
                .build();
    }

    private JSONObject extractJsonObject(String body) {
        return assertDoesNotThrow(() -> {
            logger.info("HTTP body: {}", body);
            var json = new JSONObject(body);
            return json;
        });
    }

    @BeforeAll
    static void beforeAll() throws IOException {
    }

    @AfterAll
    static void afterAll() {
    }

    @BeforeEach
    void beforeEach() throws IOException {
        var stocks = new StockReader("stocks.csv").getStockList();
        stockPrices = new StockPrices(stocks);
        brokerage = new BrokerageImpl(stocks, stockPrices);
        tradeServer = new TradeServer(port, 10, new BrokerServiceImpl(brokerage));
        tradeServer.start();
        httpClient = HttpClient.newHttpClient();
    }

    @AfterEach
    void afterEach() {
        tradeServer.stop(1);
    }

    @Test
    @DisplayName("/prices")
    public void prices_endpoint() throws URISyntaxException, IOException, InterruptedException {
        var request = request("GET", "/prices");
        var response = httpClient.send(request, BodyHandlers.ofString());
        logger.info("HTTP body: {}", response.body());

        assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());

        // could be an array or an object
        if (response.body().startsWith("[")) {
            logger.info("JSON: {}", new JSONArray(response.body()));
        } else {
            extractJsonObject(response.body());
        }
    }

    @Test
    @DisplayName("/register")
    public void register_client_endpoint() throws URISyntaxException, IOException, InterruptedException {
        var request = request("POST", "/register?clientId=Bob&funds=1000");
        var response = httpClient.send(request, BodyHandlers.ofString());
        assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());
        extractJsonObject(response.body()); // check valid JSON
    }

    @Test
    @DisplayName("/register a duplicate client")
    public void resgister_client_endpoint_duplicate() throws URISyntaxException, IOException, InterruptedException {
        brokerage.registerClient("Bob", 1000);

        var request = request("POST", "/register?clientId=Bob&funds=1000");
        var response = httpClient.send(request, BodyHandlers.ofString());
        assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
    }

    @Nested
    class BuyStock {

        @BeforeEach
        public void register_clients() {
            brokerage.registerClient("Bob", 100000);
            brokerage.registerClient("Alice", 500);
        }

        @Test
        @DisplayName("/buy stock shares for registered client")
        public void buy_stock_shares_for_registered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "INTC";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/buy" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());
            extractJsonObject(response.body()); // check valid JSON
        }

        @Test
        @DisplayName("/buy stock with insufficient funds")
        public void buy_stock_with_insufficient_funds() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "IBM";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/buy" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

        @Test
        @DisplayName("/buy stock with insufficient_shares")
        public void buy_stock_with_insufficient_shares() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "INTC";
            int shares = 1001;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/buy" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

        @Test
        @DisplayName("/buy stock for unregistered client")
        public void buy_stock_for_unregistered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";
            var symbol = "INTC";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/buy" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

        @Test
        @DisplayName("/buy stock with invalid symbol")
        public void buy_stock_with_invalid_symbol() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "XXX";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/buy" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

    }

    @Nested
    class SellStock {

        @BeforeEach
        public void register_clients_and_buy() {
            brokerage.registerClient("Bob", 1000);
            brokerage.registerClient("Alice", 500);

            brokerage.buyShares("Alice", "INTC", 10);
        }

        @Test
        @DisplayName("/sell stock shares for regsitered client")
        public void sell_stock_shares_for_registered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "INTC";
            int shares = 5;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/sell" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());
            extractJsonObject(response.body()); // Check valid JSON
        }

        @Test
        @DisplayName("/sell unowned stock shares")
        public void sell_unowned_stock_shares() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "INTC";
            int shares = 11;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/sell" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

        @Test
        @DisplayName("/sell stock for unregistered client")
        public void sell_stock_for_unregistered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";
            var symbol = "INTC";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/sell" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

        @Test
        @DisplayName("/sell stock with invalid symbol")
        public void sell_stock_with_invalid_symbol() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Aliva";
            var symbol = "XXX";
            int shares = 10;

            var querystr = String.format("?clientId=%s&symbol=%s&shares=%d",
                    clientId, symbol, shares);

            var request = request("POST", "/sell" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

    }

    @Nested
    class GetPortfolio {

        @BeforeEach
        public void register_clients_and_buy() {
            brokerage.registerClient("Bob", 1000);
            brokerage.registerClient("Alice", 500);

            brokerage.buyShares("Alice", "INTC", 3);
            brokerage.buyShares("Alice", "VZ", 5);
            brokerage.buyShares("Bob", "IBM", 2);
        }

        @Test
        @DisplayName("/portfolio endpoint")
        public void get_portfolio_for_registered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";

            var querystr = String.format("?clientId=%s", clientId);

            var request = request("GET", "/portfolio" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());
            extractJsonObject(response.body()); // check valid JSON
        }

        @Test
        @DisplayName("/portfolio for unregistered client")
        public void get_portfolio_for_unregistered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";

            var querystr = String.format("?clientId=%s", clientId);

            var request = request("GET", "/portfolio" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }

    }

    @Nested
    class GetMarketValue {

        @BeforeEach
        public void register_clients_and_buy() {
            brokerage.registerClient("Bob", 1000);
            brokerage.registerClient("Alice", 500);

            brokerage.buyShares("Alice", "INTC", 3);
            brokerage.buyShares("Alice", "VZ", 5);
            brokerage.buyShares("Bob", "IBM", 2);
        }

        @Test
        @DisplayName("/marketvalue endpoint")
        public void get_market_value_for_registered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";

            var querystr = String.format("?clientId=%s", clientId);

            var request = request("GET", "/marketvalue" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            var jsonObject = extractJsonObject(response.body());

            assertEquals(HttpURLConnection.HTTP_OK, response.statusCode());

            String key = jsonObject.keys().next(); // Get the first key
            assertEquals(500, jsonObject.getDouble(key), 0.01);
        }

        @Test
        @DisplayName("/marketvalue for unregistered client")
        public void get_market_value_for_unregistered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";

            var querystr = String.format("?clientId=%s", clientId);

            var request = request("GET", "/marketvalue" + querystr);
            var response = httpClient.send(request, BodyHandlers.ofString());
            assertEquals(HttpURLConnection.HTTP_BAD_REQUEST, response.statusCode());
        }
    }
}
