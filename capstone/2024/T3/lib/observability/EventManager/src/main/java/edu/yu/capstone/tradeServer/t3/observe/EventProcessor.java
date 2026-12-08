package edu.yu.capstone.tradeServer.t3.observe;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

public class EventProcessor {
    private final Map<Long, Map<String, Map<Long, JsonNode>>> eventStorage = new HashMap<>();
    private final OperationConfig operationConfig;
    private final ObjectMapper mapper = new ObjectMapper();

    public EventProcessor(String operationConfigJson) throws IOException {
        this.operationConfig = new OperationConfig(operationConfigJson);
        System.out.println("EventProcessor initialized with operation configuration.");
    }

    public void processEvent(String eventJson) throws IOException {
        JsonNode eventNode = mapper.readTree(eventJson);

        long poolId = eventNode.get("poolId").asLong();
        long eventId = eventNode.get("eventID").asLong();
        String eventType = eventNode.get("eventType").asText();
        JsonNode newData = eventNode.get("data");

        System.out.println("Processing event: poolId=" + poolId + ", eventId=" + eventId + ", eventType=" + eventType);

        Map<Long, JsonNode> eventTypeEvents = eventStorage.computeIfAbsent(poolId, k -> new HashMap<>())
                .computeIfAbsent(eventType, k -> new HashMap<>());

        // Merge new data with existing data for the event
        JsonNode existingData = eventTypeEvents.get(eventId);
        if (existingData != null) {
            // If there's existing data, merge it with the new data
            ((ObjectNode) existingData).setAll((ObjectNode) newData);
        } else {
            // If there's no existing data, just put the new data
            eventTypeEvents.put(eventId, newData);
        }

        checkAndProcessOperation(poolId, eventId, eventType);
    }

    private void checkAndProcessOperation(long poolId, long eventId, String eventType) {
        if (!operationConfig.getPoolOperations().containsKey(poolId)) {
            System.out.println("No operations defined for poolId=" + poolId);
            return;
        }

        Map<String, OperationConfig.Operation> operations = operationConfig.getPoolOperations().get(poolId);
        if (!operations.containsKey(eventType)) {
            System.out.println("No operation defined for eventType=" + eventType);
            return;
        }

        OperationConfig.Operation operation = operations.get(eventType);

        try {
            if (canPerformOperation(operation, poolId, eventId, eventType)) {
                performOperation(operation, poolId, eventId, eventType);
            } else {
                System.out.println("Waiting for more data to perform operation: " + eventType);
            }
        } catch (Exception e) {
            System.err.println("Error performing operation: " + eventType + ", Error: " + e.getMessage());
        }
    }

    private boolean canPerformOperation(OperationConfig.Operation operation, long poolId, long eventId,
            String eventType) {
        Map<Long, JsonNode> eventTypeEvents = eventStorage.get(poolId).get(eventType);
        JsonNode eventNode = eventTypeEvents.get(eventId);

        for (String key : operation.keys) {
            if (!eventNode.has(key)) {
                return false;
            }
        }
        return true;
    }

    private void performOperation(OperationConfig.Operation operation, long poolId, long eventId, String eventType) {
        Map<Long, JsonNode> eventTypeEvents = eventStorage.get(poolId).get(eventType);
        JsonNode eventNode = eventTypeEvents.get(eventId);
        double result = 0;
        // Simplistic binary operation handling for illustration. Needs extension for
        // complex operations.
        for (int i = 0; i < operation.keys.length - 1; i += 2) {
            String key1 = operation.keys[i];
            String key2 = operation.keys[i + 1];
            double value1 = eventNode.get(key1).asDouble();
            double value2 = eventNode.get(key2).asDouble();
            result += OperationType.apply(operation.operationType, value1, value2);
        }

        System.out.println("Operation " + eventType + " performed for eventId=" + eventId + ". Result: " + result);
        // Result processing or storage can be added here.
    }
}
