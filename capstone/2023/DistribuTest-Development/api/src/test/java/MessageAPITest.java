import message.*;
import message.address.Address;
import message.impl.InetAddressImpl;
import message.impl.NodeMessageImpl;
import org.junit.Assert;
import org.junit.Test;

import java.io.*;
import java.nio.charset.StandardCharsets;

public class MessageAPITest {
    @Test
    public void NodeMessageAPITest(){
        try {

            byte[] payload = "Hello World".getBytes(StandardCharsets.UTF_8);

            NodeMessage message = new NodeMessageImpl()
                    .addSourceHost("localhost")
                    .addSourcePort(9000)
                    .addDestinationHost("0.0.0.0")
                    .addDestinationPort(9000)
                    .addState(1)
                    .addPayload(payload)
                    .addMessageType(0); // IDK what this should be set to
                    

            byte[] destPayload = message.getNetworkPayload();

            NodeMessageImpl newMessage = new NodeMessageImpl(destPayload);

            Assert.assertEquals(message, newMessage);

            Assert.assertArrayEquals(message.getMessagePayload(), newMessage.getMessagePayload());

        }catch(IOException | ClassNotFoundException e){
            Assert.fail("failed to serialize and deserialize inet destination");
        }
    }

    @Test
    public void InetDestinationAPITest() {
        try {
            Address destination = new InetAddressImpl()
                    .setHost("localhost")
                    .setPort(9000);

            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            ObjectOutputStream oos = new ObjectOutputStream(bos);
            oos.writeObject(destination);
            oos.flush();

            byte[] destPayload = bos.toByteArray();

            ByteArrayInputStream bis = new ByteArrayInputStream(destPayload);
            ObjectInputStream ois = new ObjectInputStream(bis);
            InetAddressImpl newDestination = (InetAddressImpl) ois.readObject();

            Assert.assertEquals(destination, newDestination);

        }catch(IOException | ClassNotFoundException e){
            Assert.fail("failed to serialize and deserialize inet destination");
        }
    }
}
