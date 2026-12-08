package com.dt.proxy.server.conf;

public class EnvConf {

    // Proxy Server Protocol Configuration
    private static final String TCP_ENABLED = "ENABLE_TCP";
    private static final String UDP_ENABLED = "ENABLE_UDP";


    // Proxy Client Server Environment Variables Configuration
    public static final String CLIENT_SERVER_HOST = "CLIENT_SERVER_HOST";
    public static final String CLIENT_SERVER_TCP_PORT = "CLIENT_SERVER_TCP_PORT";
    public static final String CLIENT_SERVER_UDP_PORT = "CLIENT_SERVER_UDP_PORT";

    // Proxy Server Environment Variables Configuration
    public static final String PROXY_SERVER_TCP_PORT = "PROXY_SERVER_TCP_PORT";
    public static final String PROXY_SERVER_UDP_PORT = "PROXY_SERVER_UDP_PORT";


    // Defaults to true unless otherwise specified by false or 0
    public static boolean isTcpEnabled() {
        return isEnabled(TCP_ENABLED);
    }


    // Defaults to true unless otherwise specified by false or 0
    public static boolean isUdpEnabled() {
        return isEnabled(UDP_ENABLED);
    }
    private static boolean isEnabled(String enabled) {
        if (System.getenv(enabled) == null) {
            return true;
        } else if (System.getenv(enabled).equalsIgnoreCase("true")
                || System.getenv(enabled).equalsIgnoreCase("1")) {
            return true;
        } else if (System.getenv(enabled).equalsIgnoreCase("false")
                || System.getenv(enabled).equalsIgnoreCase("0")) {
            return false;
        } else {
            return true;
        }
    }
}
