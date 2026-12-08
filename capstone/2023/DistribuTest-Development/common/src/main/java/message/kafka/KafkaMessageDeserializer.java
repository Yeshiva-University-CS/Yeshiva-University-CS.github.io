package message.kafka;

import java.nio.ByteBuffer;

import org.apache.kafka.common.serialization.Deserializer;

import message.address.Address;
import message.impl.InetAddressImpl;

public class KafkaMessageDeserializer implements Deserializer<KafkaMessage> {

    @Override
    public KafkaMessage deserialize(String topic, byte[] data) {
        ByteBuffer buffer = ByteBuffer.wrap(data);
        int sourceHostLength = buffer.getInt();
        byte[] sourceHostBytes = new byte[sourceHostLength];
        buffer.get(sourceHostBytes);
        String sourceHost = new String(sourceHostBytes);
        int sourcePort = buffer.getInt();
        int destinationHostLength = buffer.getInt();
        byte[] destinationHostBytes = new byte[destinationHostLength];
        buffer.get(destinationHostBytes);
        String destinationHost = new String(destinationHostBytes);
        int destinationPort = buffer.getInt();

        Address source = new InetAddressImpl().setHost(sourceHost).setPort(sourcePort);
        Address destination = new InetAddressImpl().setHost(destinationHost).setPort(destinationPort);
        int state = buffer.getInt();
        int messageType = buffer.getInt();
        boolean isSentinel = buffer.getInt() == 1;

        KafkaMessage message = new KafkaMessage(source, destination, state, messageType, isSentinel);
        return message;
    }

}
