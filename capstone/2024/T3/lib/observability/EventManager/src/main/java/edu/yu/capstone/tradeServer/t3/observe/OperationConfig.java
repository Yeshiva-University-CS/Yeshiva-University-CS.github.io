package edu.yu.capstone.tradeServer.t3.observe;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;

public class OperationConfig {
    // Map of poolId to its operations
    private final Map<Long, Map<String, Operation>> poolOperations = new HashMap<>();

    public OperationConfig(String jsonConfig) throws IOException {
        ObjectMapper mapper = new ObjectMapper();
        JsonNode root = mapper.readTree(jsonConfig);

        root.fields().forEachRemaining(entry -> {
            Long poolId = Long.parseLong(entry.getKey());
            JsonNode operationsNode = entry.getValue().get("operations"); // Adjusted to get the "operations" node
            if (operationsNode != null) {
                Map<String, Operation> operations = mapper.convertValue(operationsNode, new TypeReference<Map<String, Operation>>() {});
                poolOperations.put(poolId, operations);
            }
        });

        System.out.println("Created Configuration: " + poolOperations);
    }

    public Map<Long, Map<String, Operation>> getPoolOperations() {
        return poolOperations;
    }

    public static class Operation {
        public OperationType operationType;
        public String[] keys;
        public String resultKey;

        @Override
        public String toString() {
            return "Operation{" +
                    "operationType=" + operationType +
                    ", keys=" + Arrays.toString(keys) +
                    ", resultKey='" + resultKey + '\'' +
                    '}';
        }
    }

    @Override
    public String toString() {
        return "OperationConfig{" +
                "poolOperations=" + poolOperations +
                '}';
    }
}
