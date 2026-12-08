package command;

import message.ProxyMessage;
import message.address.Address;

import java.io.IOException;

public interface CommandDispatcher {
    void send(ProxyMessage message, Address address) throws IOException;
}
