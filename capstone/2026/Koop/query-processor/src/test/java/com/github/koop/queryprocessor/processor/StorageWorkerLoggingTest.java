package com.github.koop.queryprocessor.processor;

import com.github.koop.common.metadata.ErasureSetConfiguration;
import com.github.koop.common.metadata.ErasureSetConfiguration.ErasureSet;
import com.github.koop.common.metadata.ErasureSetConfiguration.Machine;
import com.github.koop.common.metadata.MemoryFetcher;
import com.github.koop.common.metadata.MetadataClient;
import com.github.koop.common.metadata.PartitionSpreadConfiguration;
import com.github.koop.common.metadata.PartitionSpreadConfiguration.PartitionSpread;
import com.github.koop.common.pubsub.MemoryPubSub;
import com.github.koop.common.pubsub.PubSubClient;
import org.apache.logging.log4j.Level;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.core.LogEvent;
import org.apache.logging.log4j.core.LoggerContext;
import org.apache.logging.log4j.core.appender.AbstractAppender;
import org.apache.logging.log4j.core.config.AppenderRef;
import org.apache.logging.log4j.core.config.Configuration;
import org.apache.logging.log4j.core.config.LoggerConfig;
import org.apache.logging.log4j.core.config.Property;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.ByteArrayInputStream;
import java.net.InetSocketAddress;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Verifies that StorageWorker actually emits log events through log4j2.
 *
 * The key thing under test: are log events flowing through the log4j2 pipeline at all?
 * A CapturingAppender is wired programmatically into the live LoggerContext so any
 * silent-failure mode (wrong binding, misconfigured logger, missing appender) is caught.
 */
class StorageWorkerLoggingTest {

    private static final String APPENDER_NAME = "StorageWorkerLoggingTestAppender";
    private static final String LOGGER_NAME = StorageWorker.class.getName();

    private CapturingAppender capturingAppender;
    private LoggerContext loggerContext;

    private List<AckingFakeStorageNodeServer> nodes;
    private StorageWorker worker;

    @BeforeEach
    void setUp() throws Exception {
        loggerContext = (LoggerContext) LogManager.getContext(false);
        Configuration config = loggerContext.getConfiguration();

        capturingAppender = new CapturingAppender(APPENDER_NAME);
        capturingAppender.start();
        config.addAppender(capturingAppender);

        // Wire a dedicated logger config for StorageWorker at DEBUG.
        AppenderRef ref = AppenderRef.createAppenderRef(APPENDER_NAME, null, null);
        LoggerConfig loggerConfig = LoggerConfig.createLogger(
                false, Level.DEBUG, LOGGER_NAME, "true",
                new AppenderRef[]{ref}, new Property[0], config, null);
        loggerConfig.addAppender(capturingAppender, null, null);
        config.addLogger(LOGGER_NAME, loggerConfig);
        loggerContext.updateLoggers();

        PubSubClient pubSub = new PubSubClient(new MemoryPubSub());
        pubSub.start();

        nodes = new ArrayList<>();
        for (int i = 0; i < 9; i++) nodes.add(new AckingFakeStorageNodeServer(pubSub));

        List<InetSocketAddress> set = nodes.stream().map(AckingFakeStorageNodeServer::address).toList();

        MemoryFetcher fetcher = new MemoryFetcher();
        MetadataClient metadataClient = new MetadataClient(fetcher);
        metadataClient.start();
        fetcher.update(buildErasureSetConfig(set, set, set));
        fetcher.update(buildPartitionSpreadConfig());

        worker = new StorageWorker(metadataClient, new CommitCoordinator(pubSub, 0));
    }

    @AfterEach
    void tearDown() throws Exception {
        if (worker != null) worker.shutdown();
        if (nodes != null) nodes.forEach(n -> { try { n.close(); } catch (Exception ignored) {} });

        Configuration config = loggerContext.getConfiguration();
        config.removeLogger(LOGGER_NAME);
        loggerContext.updateLoggers();
    }

    @Test
    void storageWorkerUsesLog4j2CoreLogger() {
        // Proves log4j2-core is the active binding, not a no-op or foreign provider.
        String factoryClass = LogManager.getFactory().getClass().getName();
        assertTrue(factoryClass.startsWith("org.apache.logging.log4j"),
                "Expected log4j2 LoggerContextFactory but got: " + factoryClass);

        org.apache.logging.log4j.Logger logger = LogManager.getLogger(StorageWorker.class);
        assertTrue(logger instanceof org.apache.logging.log4j.core.Logger,
                "StorageWorker logger should be a log4j2 core Logger but was: " + logger.getClass().getName());
    }

    @Test
    void putProducesLogEvents() throws Exception {
        byte[] data = new byte[1024];
        worker.put(UUID.randomUUID(), "bucket", "key", data.length, new ByteArrayInputStream(data));

        // Filter to events whose logger name is exactly StorageWorker — the appender
        // is only attached to the StorageWorker LoggerConfig (not root), so framework
        // loggers like Jetty cannot reach it, but we assert the name explicitly anyway.
        List<LogEvent> storageWorkerEvents = capturingAppender.getEvents().stream()
                .filter(e -> e.getLoggerName().equals(LOGGER_NAME))
                .toList();
        assertFalse(storageWorkerEvents.isEmpty(),
                "StorageWorker.put() produced no log events from " + LOGGER_NAME);
    }

    @Test
    void getProducesLogEvents() throws Exception {
        byte[] data = new byte[512];
        worker.put(UUID.randomUUID(), "bucket", "get-key", data.length, new ByteArrayInputStream(data));
        capturingAppender.clear();

        worker.get(UUID.randomUUID(), "bucket", "get-key");

        List<LogEvent> storageWorkerEvents = capturingAppender.getEvents().stream()
                .filter(e -> e.getLoggerName().equals(LOGGER_NAME))
                .toList();
        assertFalse(storageWorkerEvents.isEmpty(),
                "StorageWorker.get() produced no log events from " + LOGGER_NAME);
    }

    // -------------------------------------------------------------------------
    // Cluster bootstrap helpers (mirrors StorageWorkerApiTest)
    // -------------------------------------------------------------------------

    private static ErasureSetConfiguration buildErasureSetConfig(
            List<InetSocketAddress> s1, List<InetSocketAddress> s2, List<InetSocketAddress> s3) {
        ErasureSetConfiguration config = new ErasureSetConfiguration();
        config.setErasureSets(List.of(toErasureSet(1, s1), toErasureSet(2, s2), toErasureSet(3, s3)));
        return config;
    }

    private static ErasureSet toErasureSet(int number, List<InetSocketAddress> addresses) {
        ErasureSet es = new ErasureSet();
        es.setNumber(number);
        es.setN(9);
        es.setM(6);
        es.setWriteQuorum(7);
        es.setMachines(addresses.stream().map(addr -> {
            Machine m = new Machine();
            m.setIp(addr.getHostString());
            m.setPort(addr.getPort());
            return m;
        }).toList());
        return es;
    }

    private static PartitionSpreadConfiguration buildPartitionSpreadConfig() {
        PartitionSpreadConfiguration ps = new PartitionSpreadConfiguration();
        List<PartitionSpread> spreads = new ArrayList<>();
        for (int s = 0; s < 3; s++) {
            PartitionSpread spread = new PartitionSpread();
            spread.setErasureSet(s + 1);
            spread.setPartitions(List.of(s * 2, s * 2 + 1));
            spreads.add(spread);
        }
        ps.setPartitionSpread(spreads);
        return ps;
    }

    // -------------------------------------------------------------------------
    // Minimal in-process capturing appender
    // -------------------------------------------------------------------------

    private static class CapturingAppender extends AbstractAppender {

        private final List<LogEvent> events = new ArrayList<>();

        CapturingAppender(String name) {
            super(name, null, null, true, Property.EMPTY_ARRAY);
        }

        @Override
        public synchronized void append(LogEvent event) {
            events.add(event.toImmutable());
        }

        synchronized List<LogEvent> getEvents() {
            return List.copyOf(events);
        }

        synchronized void clear() {
            events.clear();
        }
    }
}
