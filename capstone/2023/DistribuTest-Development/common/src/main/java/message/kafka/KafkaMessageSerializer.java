package message.kafka;

import java.nio.ByteBuffer;

import org.apache.kafka.common.serialization.Serializer;

import message.address.Address;

public class KafkaMessageSerializer implements Serializer<KafkaMessage> {

    @Override
    public byte[] serialize(String topic, KafkaMessage data) {
        Address source = data.getSource();
        Address destination = data.getDestination();
        int state = data.getState();
        int messageType = data.getMessageType();

        ByteBuffer buffer = ByteBuffer.allocate(
                source.getHost().getBytes().length + destination.getHost().getBytes().length + (7 * Integer.BYTES));
        buffer.putInt(source.getHost().getBytes().length);
        buffer.put(source.getHost().getBytes());
        buffer.putInt(source.getPort());
        buffer.putInt(destination.getHost().getBytes().length);
        buffer.put(destination.getHost().getBytes());
        buffer.putInt(destination.getPort());
        buffer.putInt(state);
        buffer.putInt(messageType);
        buffer.putInt(data.getIsSentinel() ? 1 : 0);
        return buffer.array();
    }

}
