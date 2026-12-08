package edu.yu.parallel;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.io.IOException;
import java.net.URISyntaxException;
import java.util.concurrent.TimeUnit;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.Nested;

import edu.yu.parallel.Brokerage.InsufficientFundsException;
import edu.yu.parallel.Brokerage.InsufficientSharesException;
import edu.yu.parallel.Impl.BrokerageImpl;

@Timeout(value = 10, unit = TimeUnit.SECONDS)
public class FunctionalityTest {
    private static final Logger logger = LogManager.getLogger(FunctionalityTest.class);

    private StockPrices stockPrices;
    private Brokerage brokerage;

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
    }

    @AfterEach
    void afterEach() {
    }

    @Test
    @DisplayName("get prices")
    public void get_stock_prices() throws URISyntaxException, IOException, InterruptedException {
        var prices = brokerage.getStockPrices().values().stream().toList();
        var total = prices.stream().mapToDouble(Double::doubleValue).sum();

        logger.info("{} stocks totalling {}", prices.size(), total);

        assertEquals(30, prices.size());
        assertEquals(5344.63, total);
    }

    @Test
    @DisplayName("verify prices are updating")
    public void verify_prices_are_updating() throws URISyntaxException, IOException, InterruptedException {
        stockPrices.startUpdates();
        Thread.sleep(2000); // Wait for the prices to update

        var prices = brokerage.getStockPrices().values().stream().toList();
        var total = prices.stream().mapToDouble(Double::doubleValue).sum();

        logger.info("{} stocks totalling {}", prices.size(), total);

        assertEquals(30, prices.size());
        assertNotEquals(5344.63, total);
    }

    @Test
    @DisplayName("register a client")
    public void register_client() throws URISyntaxException, IOException, InterruptedException {
        var portfolio = brokerage.registerClient("Alice", 500D);

        assertEquals("Alice", portfolio.getClientId());
        assertEquals(500D, portfolio.getBalance());
        assertEquals(0, portfolio.getStockPositions().size());
    }

    @Test
    @DisplayName("register a duplicate client")
    public void resgister_duplicate_client() throws URISyntaxException, IOException, InterruptedException {
        brokerage.registerClient("Bob", 1000);

        assertThrows(IllegalArgumentException.class, () -> {
            brokerage.registerClient("Bob", 500D);
        });
    }

    @Nested
    class BuyStock {

        @BeforeEach
        public void register_clients() {
            brokerage.registerClient("Bob", 100000);
            brokerage.registerClient("Alice", 500);
        }

        @Test
        @DisplayName("buy stock shares for registered client")
        public void buy_stock_shares_for_registered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "INTC";
            int shares = 10;

            var portfolio = brokerage.buyShares(clientId, symbol, shares);

            assertEquals(clientId, portfolio.getClientId());
            assertEquals(10, portfolio.getStockPositions().get(symbol));
            assertEquals(99666.30, portfolio.getBalance(), 0.1);
        }

        @Test
        @DisplayName("buy additional stock shares")
        public void buy_additional_stock_shares()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "INTC";

            int shares = 10;

            brokerage.buyShares(clientId, symbol, shares);

            var portfolio = brokerage.buyShares(clientId, symbol, shares);

            assertEquals(clientId, portfolio.getClientId());
            assertEquals(20, portfolio.getStockPositions().get(symbol));
            assertEquals(99332.60, portfolio.getBalance(), 0.1);
        }

        @Test
        @DisplayName("buy stock with insufficient funds")
        public void buy_stock_with_insufficient_funds() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "IBM";
            int shares = 10;

            assertThrows(InsufficientFundsException.class, () -> {
                brokerage.buyShares(clientId, symbol, shares);
            });
        }

        @Test
        @DisplayName("buy stock with insufficient_shares")
        public void buy_stock_with_insufficient_shares() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "INTC";
            int shares = 1001;

            assertThrows(InsufficientSharesException.class, () -> {
                brokerage.buyShares(clientId, symbol, shares);
            });
        }

        @Test
        @DisplayName("buy stock for unregistered client")
        public void buy_stock_for_unregistered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";
            var symbol = "INTC";
            int shares = 10;

            assertThrows(IllegalArgumentException.class, () -> {
                brokerage.buyShares(clientId, symbol, shares);
            });
        }

        @Test
        @DisplayName("buy stock with invalid symbol")
        public void buy_stock_with_invalid_symbol() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Bob";
            var symbol = "XXX";
            int shares = 10;

            assertThrows(IllegalArgumentException.class, () -> {
                brokerage.buyShares(clientId, symbol, shares);
            });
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
        @DisplayName("sell stock shares for regsitered client")
        public void sell_stock_shares_for_registered_client() {
            var clientId = "Alice";
            var symbol = "INTC";
            int shares = 5;

            var portfolio = brokerage.sellShares(clientId, symbol, shares);

            assertEquals(clientId, portfolio.getClientId());
            assertEquals(5, portfolio.getStockPositions().get(symbol));
            assertEquals(333.15, portfolio.getBalance(), 0.1);
        }

        @Test
        @DisplayName("sell additioanl stock shares")
        public void sell_additional_stock_shares()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "INTC";
            int shares = 5;

            brokerage.sellShares(clientId, symbol, shares);

            var portfolio = brokerage.sellShares(clientId, symbol, 1);

            assertEquals(clientId, portfolio.getClientId());
            assertEquals(4, portfolio.getStockPositions().get(symbol));
            assertEquals(366.52, portfolio.getBalance(), 0.1);
        }

        @Test
        @DisplayName("sell unowned stock shares")
        public void sell_unowned_stock_shares() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";
            var symbol = "INTC";
            int shares = 11;

            assertThrows(InsufficientSharesException.class, () -> {
                brokerage.sellShares(clientId, symbol, shares);
            });
        }

        @Test
        @DisplayName("sell stock for unregistered client")
        public void sell_stock_for_unregistered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";
            var symbol = "INTC";
            int shares = 10;

            assertThrows(IllegalArgumentException.class, () -> {
                brokerage.sellShares(clientId, symbol, shares);
            });
        }

        @Test
        @DisplayName("sell stock with invalid symbol")
        public void sell_stock_with_invalid_symbol() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Aliva";
            var symbol = "XXX";
            int shares = 10;

            assertThrows(IllegalArgumentException.class, () -> {
                brokerage.sellShares(clientId, symbol, shares);
            });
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
        @DisplayName("get portfolio for registered client")
        public void get_portfolio_for_registered_client() throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Alice";

            var portfolio = brokerage.getClientPortfolio(clientId);
            assertEquals(clientId, portfolio.getClientId());
            assertEquals(3, portfolio.getStockPositions().get("INTC"));
            assertEquals(5, portfolio.getStockPositions().get("VZ"));
            assertEquals(231.69, portfolio.getBalance(), 0.1);
        }

        @Test
        @DisplayName("get portfolio for unregistered client")
        public void get_portfolio_for_unregistered_client()
                throws URISyntaxException, IOException, InterruptedException {
            var clientId = "Akiva";

            assertThrows(IllegalArgumentException.class, () -> {
                brokerage.getClientPortfolio(clientId);
            });
        }

    }
}
