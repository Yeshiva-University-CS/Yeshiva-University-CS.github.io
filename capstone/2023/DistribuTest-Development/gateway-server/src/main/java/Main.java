public class Main {
    public static void main(String[] args) {

        int port = Integer.parseInt(System.getenv("DT_GATEWAY_PORT"));
        int maxRetries = Integer.parseInt(System.getenv("DT_GATEWAY_MAX_RETRIES"));
        int retryTimeoutSeconds = Integer.parseInt(System.getenv("DT_GATEWAY_RETRY_TIMEOUT_SECONDS"));

        GatewayServer gatewayServer = new GatewayServer(port, retryTimeoutSeconds, maxRetries);
        gatewayServer.start();

    }
}
