package edu.yu.parallel;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.text.DecimalFormat;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.RepeatedTest;
import org.junit.jupiter.api.Timeout;

import edu.yu.parallel.Brokerage.InsufficientFundsException;
import edu.yu.parallel.Brokerage.InsufficientSharesException;
import edu.yu.parallel.Impl.BrokerageImpl;

@Timeout(value = 10, unit = TimeUnit.SECONDS)
public class ConcurrencyTest {
    private static final Logger logger = LogManager.getLogger(ConcurrencyTest.class);
    private static final int CONCURRENCY = 10;
    private static final int REPETITION = 4;

    private StockPrices stockPrices;
    private Brokerage brokerage;
    private ExecutorService executorService;

    private List<String> clients;
    private List<String> symbols;
    private final Random random = new Random();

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
        executorService = Executors.newFixedThreadPool(CONCURRENCY);

        clients = IntStream.range(1, CONCURRENCY + 1).boxed()
                .map(i -> "C" + i.toString())
                .toList();

        symbols = stockPrices.getStockPrices().keySet().stream().toList();
    }

    @AfterEach
    void afterEach() {
        executorService.shutdownNow();
    }

    @Nested
    class RegisterDifferentClients {

        @RepeatedTest(REPETITION)
        @DisplayName("register different clients concurrently")
        public void register_different_clients() {

            var latch = new CountDownLatch(1);

            List<FutureTask<Integer>> tasks = clients.stream()
                    .map(client -> new FutureTask<Integer>(() -> {
                        try {
                            latch.await();
                            brokerage.registerClient(client, 1000);
                            return 1;
                        } catch (InterruptedException e) {
                            logger.info(client + " thread interrupted");
                            return 0;
                        } catch (IllegalArgumentException e) {
                            logger.info(client + " already registered");
                            return 0;
                        }
                    })).toList();

            tasks.forEach(task -> executorService.submit(task));
            latch.countDown();

            int succeeded = tasks.stream().mapToInt(task -> {
                try {
                    return task.get();
                } catch (InterruptedException e) {
                } catch (ExecutionException e) {
                }
                return 0;
            }).sum();

            assertEquals(CONCURRENCY, succeeded);

            clients.forEach(client -> {
                var portfolio = brokerage.getClientPortfolio(client);
                assertEquals(1000, portfolio.getBalance());
            });
        }
    }

    @Nested
    class RegisterSameClient {

        @RepeatedTest(REPETITION)
        @DisplayName("register same client concurrently")
        public void register_same_client() {

            var latch = new CountDownLatch(1);

            List<FutureTask<Integer>> tasks = IntStream.range(1, CONCURRENCY + 1).boxed()
                    .map(i -> "C1")
                    .map(client -> new FutureTask<Integer>(() -> {
                        try {
                            latch.await();
                            brokerage.registerClient(client, 1000);
                            return 1;
                        } catch (InterruptedException e) {
                            logger.info(client + " thread interrupted");
                            return 0;
                        } catch (IllegalArgumentException e) {
                            logger.info(client + " already registered");
                            return 0;
                        }
                    })).toList();

            tasks.forEach(task -> executorService.submit(task));
            latch.countDown();

            int succeeded = tasks.stream().mapToInt(task -> {
                try {
                    return task.get();
                } catch (InterruptedException e) {
                } catch (ExecutionException e) {
                }
                return 0;
            }).sum();

            assertEquals(1, succeeded);

            var portfolio = brokerage.getClientPortfolio("C1");
            assertEquals(1000, portfolio.getBalance());
        }

    }

    @Nested
    class BuyStockShares {

        @BeforeEach
        public void register_clients() {
            clients.forEach(client -> brokerage.registerClient(client, 10000));
        }

        @RepeatedTest(REPETITION)
        @DisplayName("buy shares concurrently")
        public void multiple_clients_buy_shares_of_same_stock() {

            int SHARES = 200;
            String SYMBOL = "DIS"; // 86.21 per share

            var latch = new CountDownLatch(1);

            List<FutureTask<Integer>> tasks = clients.stream()
                    .map(client -> new FutureTask<Integer>(() -> {
                        try {
                            latch.await();
                            Portfolio portfolio = null;
                            for (int i = 0; i < SHARES; i++) {
                                try {
                                    portfolio = brokerage.buyShares(client, SYMBOL, 1);
                                } catch (InsufficientFundsException e) {
                                } catch (InsufficientSharesException e) {
                                }
                            }
                            if (portfolio == null)
                                return 0;
                            else
                                return portfolio.getStockPositions().get(SYMBOL);
                        } catch (InterruptedException e) {
                            logger.info(client + " thread interrupted");
                            return 0;
                        }
                    })).toList();

            tasks.forEach(task -> executorService.submit(task));
            latch.countDown();

            int sharesHeld = tasks.stream().mapToInt(task -> {
                try {
                    return task.get();
                } catch (InterruptedException e) {
                } catch (ExecutionException e) {
                }
                return 0;
            }).sum();

            assertEquals(1000, sharesHeld);

            sharesHeld = clients.stream()
                    .mapToInt(client -> brokerage.getClientPortfolio(client)
                            .getStockPositions()
                            .getOrDefault(SYMBOL, 0))
                    .sum();

            assertEquals(1000, sharesHeld);

            double balance = clients.stream()
                    .mapToDouble(client -> brokerage.getClientPortfolio(client).getBalance())
                    .sum();

            assertEquals(13790, balance, 0.01);
        }

    }

    @Nested
    class SellStockShares {
        String SYMBOL = "VZ"; // 33.64 per share
        int SHARES = 100;

        @BeforeEach
        public void register_clients_and_buy_stocks() {
            clients.forEach(client -> {
                brokerage.registerClient(client, 3365);
                brokerage.buyShares(client, SYMBOL, SHARES);
            });
        }

        @RepeatedTest(REPETITION)
        @DisplayName("sell shares concurrently")
        public void multiple_clients_sell_shares_of_same_stock() {

            var latch = new CountDownLatch(1);

            List<FutureTask<Integer>> tasks = clients.stream()
                    .map(client -> new FutureTask<Integer>(() -> {
                        try {
                            latch.await();
                            Portfolio portfolio = brokerage.getClientPortfolio(client);
                            for (int i = 0; i < SHARES - 1; i++) {
                                try {
                                    portfolio = brokerage.sellShares(client, SYMBOL, 1);
                                } catch (InsufficientSharesException e) {
                                    logger.info("here");
                                }
                            }
                            return portfolio.getStockPositions().get(SYMBOL);
                        } catch (InterruptedException e) {
                            logger.info(client + " thread interrupted");
                            return 0;
                        }
                    })).toList();

            tasks.forEach(task -> executorService.submit(task));
            latch.countDown();

            int sharesHeld = tasks.stream().mapToInt(task -> {
                try {
                    return task.get();
                } catch (InterruptedException e) {
                } catch (ExecutionException e) {
                }
                return 0;
            }).sum();

            assertEquals(clients.size(), sharesHeld);

            sharesHeld = clients.stream()
                    .mapToInt(client -> brokerage.getClientPortfolio(client)
                            .getStockPositions()
                            .getOrDefault(SYMBOL, 0))
                    .sum();

            assertEquals(clients.size(), sharesHeld);

            double balance = clients.stream()
                    .mapToDouble(client -> brokerage.getClientPortfolio(client).getBalance())
                    .sum();

            assertEquals(33313.60, balance, 0.01);
        }
    }

    @Nested
    class StressTest {

        private final int INITIAL_BALANCE = 10000;

        private String randomStock() {
            return symbols.get(random.nextInt(symbols.size()));
        }

        private int randomShares() {
            return random.nextInt(5) + 1;
        }

        @BeforeEach
        public void register_clients() {
            clients.forEach(client -> brokerage.registerClient(client, INITIAL_BALANCE));
        }

        @RepeatedTest(REPETITION)
        @DisplayName("buy and sell shares concurrently")
        public void run_random_buy_sells() {

            var latch = new CountDownLatch(1);

            clients.stream().forEach(client -> {
                executorService.submit(() -> {
                    int buys = 0, sells = 0, nofunds = 0, noshares = 0;
                    try {
                        latch.await();
                        while (!Thread.currentThread().isInterrupted()) {
                            var stock = randomStock();
                            var shares = randomShares();
                            var buy = random.nextBoolean();

                            try {
                                if (buy) {
                                    brokerage.buyShares(client, stock, shares);
                                    buys++;
                                } else {
                                    brokerage.sellShares(client, stock, shares);
                                    sells++;
                                }
                            } catch (InsufficientFundsException e) {
                                nofunds++;
                            } catch (InsufficientSharesException e) {
                                noshares++;
                            }
                        }
                    } catch (InterruptedException e) {
                        logger.info("Thread interrupted");
                        Thread.currentThread().interrupt();
                    } finally {
                        logger.info("{}: buys={}, sells={}, nofunds={}, noshares={}", client, buys, sells, nofunds,
                                noshares);
                    }
                });
            });

            latch.countDown();
            logger.info("Let it run for a bit ...");

            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                logger.info("Sleep interrupted");
            }

            logger.info("Interrupting threads ...");
            executorService.shutdownNow();

            var prices = brokerage.getStockPrices();

            logger.info("Checking market value ...");
            clients.forEach(client -> {

                var portfolio = brokerage.getClientPortfolio(client);

                double marketValue = portfolio.getBalance();
                for (var entry : portfolio.getStockPositions().entrySet()) {
                    String symbol = entry.getKey();
                    int shares = entry.getValue();
                    double price = prices.get(symbol);
                    marketValue += shares * price;
                }

                assertEquals(INITIAL_BALANCE, marketValue, 0.01);
            });

            logger.info("Checking shares ...");

            clients.stream()
                    .map(client -> brokerage.getClientPortfolio(client)
                            .getStockPositions())
                    .flatMap(map -> map.entrySet().stream())
                    .collect(
                            Collectors.groupingBy(
                                    Map.Entry::getKey,
                                    Collectors.summingInt(Map.Entry::getValue)))
                    .forEach((stock, shares) -> {
                        logger.info("stock: {} = {} shares", stock, shares);
                        assertEquals(true, shares < 1000);
                    });
        }
    }

    @Nested
    class LockingEfficienyTest {
        private final int INITIAL_BALANCE = 10000;

        @BeforeEach
        public void register_clients() {
            clients.forEach(client -> brokerage.registerClient(client, INITIAL_BALANCE));
        }

        @RepeatedTest(REPETITION)
        @DisplayName("timing for non-overlapping buy/sells")
        public void run_non_overlapping_buy_sell() throws InterruptedException, ExecutionException {

            var latch = new CountDownLatch(1);

            var futures = new ArrayList<Future<Integer>>();

            IntStream.range(0, clients.size()).forEach(idx -> {
                var client = clients.get(idx);
                var symbol = symbols.get(idx);

                futures.add(executorService.submit(() -> {
                    int buys = 0, sells = 0, nofunds = 0, noshares = 0;
                    try {
                        latch.await();
                        while (!Thread.currentThread().isInterrupted()) {
                            try {
                                brokerage.buyShares(client, symbol, 1);
                                buys++;
                                brokerage.sellShares(client, symbol, 1);
                                sells++;

                            } catch (InsufficientFundsException e) {
                                nofunds++;
                            } catch (InsufficientSharesException e) {
                                noshares++;
                            }
                        }
                    } catch (InterruptedException e) {
                        logger.info("Time to go");
                    } finally {
                        logger.info("{}: buys={}, sells={}, nofunds={}, noshares={}", client, buys, sells, nofunds,
                                noshares);
                    }
                    return ((buys == sells) && (nofunds == 0) && (noshares == 0)) ? buys : 0;
                }));
            });

            latch.countDown();
            logger.info("Let it run for a bit ...");

            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                logger.info("Sleep interrupted");
            }

            logger.info("Interrupting threads ...");
            executorService.shutdownNow();

            var prices = brokerage.getStockPrices();

            // Results are meaningless if threading wasn't enforced
            // this will give us a sanity check
            
            logger.info("Checking market value ...");
            clients.forEach(client -> {

                var portfolio = brokerage.getClientPortfolio(client);

                double marketValue = portfolio.getBalance();
                for (var entry : portfolio.getStockPositions().entrySet()) {
                    String symbol = entry.getKey();
                    int shares = entry.getValue();
                    double price = prices.get(symbol);
                    marketValue += shares * price;
                }

                assertEquals(INITIAL_BALANCE, marketValue, 0.01);
            });

            var avgBuysSells = futures.stream().mapToLong(future -> {
                try {
                    return future.get();
                } catch (InterruptedException e) {
                } catch (ExecutionException e) {
                }
                return 0;
            }).average();

            double avg = (avgBuysSells.isPresent()) ? avgBuysSells.getAsDouble() : 0D;

            DecimalFormat df = new DecimalFormat("#,##0");
            logger.info("Average buys/sells: {}", df.format(avg));

            assertTrue(avgBuysSells.isPresent() && avgBuysSells.getAsDouble() > 1000000D);
        }
    }

    @Nested
    class PortfolioFidelityTest {

        @BeforeEach
        public void register_clients() {
            clients.forEach(client -> brokerage.registerClient(client, 10000));
        }

        @RepeatedTest(REPETITION)
        @DisplayName("timing for non-overlapping buy/sells")
        public void get_portolio_while_running_buy_sell() throws InterruptedException, ExecutionException {

            var latch = new CountDownLatch(1);

            IntStream.range(0, clients.size()).forEach(idx -> {
                var client = clients.get(idx);
                var symbol = symbols.get(idx);

                brokerage.buyShares(client, symbol, 1);
                executorService.submit(() -> {
                    try {
                        latch.await();
                        while (!Thread.currentThread().isInterrupted()) {
                            try {
                                brokerage.buyShares(client, symbol, 1);
                                brokerage.sellShares(client, symbol, 1);
                            } catch (InsufficientFundsException e) {
                            } catch (InsufficientSharesException e) {
                            }
                        }
                    } catch (InterruptedException e) {
                        logger.info("Time to go");
                    } finally {
                    }
                });
            });

            latch.countDown();
            logger.info("Let it run and make requests ...");

            for (int i = 0; i < 10000000; i++) {
                var client = clients.get(random.nextInt(CONCURRENCY));
                var portfolio = brokerage.getClientPortfolio(client);
                assertEquals(client, portfolio.getClientId());
                var positions = portfolio.getStockPositions().values().stream().findFirst();
                assertEquals(1, portfolio.getStockPositions().size());
                assertTrue(positions.isPresent() && (positions.get() == 1 || positions.get() == 2));
            }

            logger.info("Done. Interrupting threads");
            executorService.shutdownNow();
        }
    }
}
