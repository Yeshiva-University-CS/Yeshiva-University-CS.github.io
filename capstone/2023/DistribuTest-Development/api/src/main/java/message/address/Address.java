package message.address;

import message.impl.InetAddressImpl;

import java.io.Serializable;

public interface Address extends Serializable {
    String getHost();
    int getPort();
    InetAddressImpl setHost(String host);
    InetAddressImpl setPort(int port);
}
