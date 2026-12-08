package model;
import java.io.IOException;
import java.util.*;


public interface Message {
    Map<String, String> getProperties();
    Message fromPayload(byte[] payload) throws IOException, ClassNotFoundException;
    byte[] getPayload() throws IOException;
}
