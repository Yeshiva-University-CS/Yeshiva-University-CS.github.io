package message.impl;

import message.address.Address;

import java.util.Objects;

public class InetAddressImpl implements Address {
    private String host;
    private int port;

    public String getHost() {
        return host;
    }

    public int getPort() {
        return port;
    }

    @Override
    public InetAddressImpl setHost(String host) {
        this.host = host;
        return this;
    }

    @Override
    public InetAddressImpl setPort(int port) {
        this.port = port;
        return this;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        InetAddressImpl that = (InetAddressImpl) o;
        return port == that.port && Objects.equals(host, that.host);
    }

    @Override
    public int hashCode() {
        return Objects.hash(host, port);
    }

    @Override
    public String toString() {
        return "InetAddress("+host+":"+port+")";
    }
}
