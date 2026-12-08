package message.impl;

import message.NodeMessage;
import message.address.Address;
import message.payload.Payload;

import java.io.*;
import java.util.Objects;

public final class NodeMessageImpl implements NodeMessage {
    private final Address source; // where the message is coming form
    private final Address destination; // where the message is going
    private final Payload clientPayload; // the users message that they want to send in bytes
    private int state; // user defined enum for the "sending server" state
    private int messageType; // user defined enum for the "sending server" message type

    public NodeMessageImpl() {
        this.source = new InetAddressImpl();
        this.destination = new InetAddressImpl();
        this.clientPayload = new Payload();
    }

    public NodeMessageImpl(byte[] networkPayload) throws IOException, ClassNotFoundException {
        ByteArrayInputStream bis = new ByteArrayInputStream(networkPayload);
        ObjectInputStream ois = new ObjectInputStream(bis);
        NodeMessageImpl newMessage = (NodeMessageImpl) ois.readObject();
        this.source = newMessage.source;
        this.destination = newMessage.destination;
        this.state = newMessage.state;
        this.clientPayload = newMessage.clientPayload;
        this.messageType = newMessage.messageType;
    }

    public NodeMessageImpl addSourcePort(int port) {
        this.source.setPort(port);
        return this;
    }

    public NodeMessageImpl addSourceHost(String host) {
        this.source.setHost(host);
        return this;
    }

    public NodeMessageImpl addDestinationHost(String host) {
        this.destination.setHost(host);
        return this;
    }

    public NodeMessageImpl addDestinationPort(int port) {
        this.destination.setPort(port);
        return this;
    }

    public NodeMessageImpl addState(int state) {
        this.state = state;
        return this;
    }

    public NodeMessageImpl addPayload(byte[] clientPayload) {
        this.clientPayload.setBytes(clientPayload);
        return this;
    }

    public Address getSource() {
        return this.source;
    }

    public Address getDestination() {
        return this.destination;
    }

    public int getState() {
        return this.state;
    }

    public byte[] getMessagePayload() {
        return this.clientPayload.getBytes();
    }

    public byte[] getNetworkPayload() throws IOException {
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        ObjectOutputStream oos = new ObjectOutputStream(bos);
        oos.writeObject(this);
        oos.flush();
        return bos.toByteArray();
    }

    @Override
    public String toString() {
        return "NodeMessage{ " +
                "source=" + source +
                ", destination=" + destination +
                ", state=" + state +
                ", messageType=" + messageType +
                " }";
    }

    @Override
    public boolean equals(Object o) {
        if (this == o)
            return true;
        if (o == null || getClass() != o.getClass())
            return false;
        NodeMessageImpl that = (NodeMessageImpl) o;
        return Objects.equals(source, that.source)
                && Objects.equals(getDestination(), that.getDestination())
                && Objects.equals(getState(), that.getState())
                && Objects.equals(clientPayload, that.clientPayload);
    }

    @Override
    public int hashCode() {
        return Objects.hash(source, getDestination(), getState(), clientPayload);
    }

    @Override
    public int getMessageType() {
        return messageType;
    }

    public NodeMessageImpl addMessageType(int messageType) {
        this.messageType = messageType;
        return this;
    }
}
