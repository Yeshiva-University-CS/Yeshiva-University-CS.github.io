package clustermanagement;

public class GatewayNode {
    private final int port;
    private final int intervalSeconds;
    private final int maxRetries;

    public GatewayNode(int port, int intervalSeconds, int maxRetries) {
        this.port = port;
        this.intervalSeconds = intervalSeconds;
        this.maxRetries = maxRetries;
    }

    public int getPort() {
        return port;
    }

    public int getIntervalSeconds() {
        return intervalSeconds;
    }

    public int getMaxRetries() {
        return maxRetries;
    }
}
