package clusterconfig;

import java.util.Objects;

public final class Port {
    private int exposedPort;
    private final int portNumber;
    private final Protocol protocol;

    public Port(int portNumber, Protocol protocol) {
        validatePortNumber(portNumber);
        this.portNumber = portNumber;
        this.protocol = protocol;
    }

    public Port(int portNumber, Protocol protocol, int exposedPort) {
        this(portNumber, protocol);
        validatePortNumber(exposedPort);
        this.exposedPort = exposedPort;
    }

    private void validatePortNumber(int portNumber) {
        if (portNumber < 0 || portNumber > 65535) {
            throw new IllegalArgumentException("Port number must be between 0 and 65535");
        }
    }

    public int getPortNumber() {
        return portNumber;
    }

    public Protocol getProtocol() {
        return protocol;
    }

    public int getExposedPort() {
        return exposedPort;
    }

    public boolean hasExposedPort() {
        if (exposedPort == 0) {
            return false;
        }
        return true;
    }

    public enum Protocol {
        TCP,
        UDP
    }


    @Override
    public boolean equals(Object arg0) {
        if (this == arg0) {
            return true;
        }
        if (arg0 == null) {
            return false;
        }
        if (getClass() != arg0.getClass()) {
            return false;
        }
        Port other = (Port) arg0;
        return portNumber == other.portNumber;
    }

    @Override
    public int hashCode() {
        return Objects.hash(portNumber);
    }

    @Override
    public String toString() {
        return "Port [portNumber=" + portNumber + ", protocol=" + protocol + "]";
    }

}
