package model;

import java.io.*;
import java.util.Map;

public class ServerMessage implements Message{

    private final Map<String, String> props;

    public ServerMessage(Map<String, String> props) {
        this.props = props;
    }

    public ServerMessage(byte[] bytes) throws IOException, ClassNotFoundException {
        this.props = fromPayload(bytes).getProperties();
    }

    @Override
    public Map<String, String> getProperties() {
        return props;
    }

    @Override
    public Message fromPayload(byte[] payload) throws IOException, ClassNotFoundException {
        ByteArrayInputStream byteIn = new ByteArrayInputStream(payload);
        ObjectInputStream in = new ObjectInputStream(byteIn);
        Map<String, String> returnedProps = (Map<String, String>) in.readObject();
        return new ServerMessage(returnedProps);
    }

    @Override
    public byte[] getPayload() throws IOException {
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        ObjectOutputStream out = new ObjectOutputStream(baos);
        out.writeObject(props);
        return baos.toByteArray();
    }
}
