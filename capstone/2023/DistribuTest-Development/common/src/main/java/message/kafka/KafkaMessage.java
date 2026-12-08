package message.kafka;

import message.address.Address;

public class KafkaMessage {
    private final Address source;
    private final Address destination;
    private final int state;
    private final boolean isSentinel;
    private final int messageType;

    public KafkaMessage(Address source, Address destination, int state, int messageType) {
        this.source = source;
        this.destination = destination;
        this.state = state;
        this.isSentinel = false;
        this.messageType = messageType;
    }

    public KafkaMessage(Address source, Address destination, int state, int messageType, boolean isSentinel) {
        this.source = source;
        this.destination = destination;
        this.state = state;
        this.isSentinel = isSentinel;
        this.messageType = messageType;
    }

    public Address getSource() {
        return source;
    }

    public Address getDestination() {
        return destination;
    }

    public int getState() {
        return state;
    }

    public boolean getIsSentinel() {
        return isSentinel;
    }

    public int getMessageType() {
        return messageType;
    }

    @Override
    public String toString() {
        return "KafkaMessage{" +
                "src=" + source +
                ", dst=" + destination +
                ", state=" + state +
                ", messageType=" + messageType +
                ", isSentinel=" + isSentinel +
                '}';
    }

    @Override
    public int hashCode() {
        int hash = source.hashCode();
        hash = 31 * hash + destination.hashCode();
        hash = 31 * hash + state;
        hash = 31 * hash + messageType;
        hash = 31 * hash + (isSentinel ? 1 : 0);
        return hash;
    }

    @Override
    public boolean equals(Object obj) {
        return obj instanceof KafkaMessage other
                && source.equals(other.source)
                && destination.equals(other.destination)
                && state == other.state
                && messageType == other.messageType
                && isSentinel == other.isSentinel;
    }
}
