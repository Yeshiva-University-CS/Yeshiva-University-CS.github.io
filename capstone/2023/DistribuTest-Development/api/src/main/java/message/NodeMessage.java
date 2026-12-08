package message;

import message.address.Address;

import java.io.IOException;
import java.io.Serializable;

public interface NodeMessage extends Serializable {
    Address getSource();
    Address getDestination();
    int getState();
    byte[] getMessagePayload();
    byte[] getNetworkPayload() throws IOException;
    int getMessageType();
}
