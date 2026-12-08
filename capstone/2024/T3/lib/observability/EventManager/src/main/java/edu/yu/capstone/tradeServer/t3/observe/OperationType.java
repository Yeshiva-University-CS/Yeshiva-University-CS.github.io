package edu.yu.capstone.tradeServer.t3.observe;

import java.util.Arrays;
import java.util.OptionalDouble;

public enum OperationType {
    PLUS, MINUS, TIMES, DIVIDE, AVERAGE; // Add more operations as needed

    public static double apply(OperationType operation, double[] values) {
        switch (operation) {
            case PLUS:
                return Arrays.stream(values).sum();
            case TIMES:
                return Arrays.stream(values).reduce(1, (a, b) -> a * b);
            case AVERAGE:
                OptionalDouble result = Arrays.stream(values).average();
                return result.isPresent() ? result.getAsDouble() : 0;
            default:
                throw new IllegalArgumentException("Unsupported operation: " + operation);
        }
    }
}
