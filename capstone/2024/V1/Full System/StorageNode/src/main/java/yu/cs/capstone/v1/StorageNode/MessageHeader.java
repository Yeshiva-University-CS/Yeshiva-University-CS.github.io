package yu.cs.capstone.v1.StorageNode;

import java.nio.ByteBuffer;
import java.util.UUID;

/**
 * The MessageHeader class is used to represent the header of the message sent to and from the storage nodes.
 * The header is sent over TCP followed by the object.
 */
public class MessageHeader {
    public enum MessageType {
        GET, PUT, PUT_REPLICA, ACK;

        public char getChar() {
            return switch (this) {
                case GET -> 'G';
                case PUT -> 'P';
                case PUT_REPLICA -> 'R';
                case ACK -> 'A';
            };
        }

        public static MessageType getType(char c) {
            return switch (c) {
                case 'G' -> GET;
                case 'P' -> PUT;
                case 'R' -> PUT_REPLICA;
                case 'A' -> ACK;
                default -> throw new IllegalStateException("Unexpected value: " + c);
            };
        }
    }

    private final MessageType messageType;      // 2 bytes
    private final UUID fileID;                  // 16 bytes
    private final long contentLength;           // 8 bytes
    private final long requestID;               // 8 bytes
    private final boolean errorOccurred;        // 1 byte

    public final static int HEADER_SIZE = 35;   // total = 35 bytes

    private final byte[] networkPayload;
    private String stringRepresentation;

    public MessageHeader(MessageType type, UUID fileID, long contentLength) {
        this(type, fileID, contentLength, -1, false);
    }

    public MessageHeader(MessageType type, UUID fileID, long contentLength, long requestID) {
        this(type, fileID, contentLength, requestID, false);
    }

    public MessageHeader(MessageType type, UUID fileID, long contentLength, long requestID, boolean errorOccurred) {
        this.messageType = type;
        this.fileID = fileID;
        this.contentLength = contentLength;
        this.requestID = requestID;
        this.errorOccurred = errorOccurred;
        this.networkPayload = this.getNetworkPayload();
    }

    public long getRequestID() {
        return this.requestID;
    }

    public UUID getFileID() {
        return fileID;
    }

    public long getContentLength() {
        return contentLength;
    }

    public boolean getErrorOccurred(){
        return this.errorOccurred;
    }

    public MessageType getMessageType() {
        return this.messageType;
    }

    public byte[] getNetworkPayload() {
        if (this.networkPayload != null) {
            return this.networkPayload;
        }
        /*
            size of buffer = 35 bytes
         */
        ByteBuffer buffer = ByteBuffer.allocate(35);
        buffer.clear();
        buffer.putChar(this.messageType.getChar());
        buffer.putLong(this.fileID.getMostSignificantBits());
        buffer.putLong(this.fileID.getLeastSignificantBits());
        buffer.putLong(this.contentLength);
        buffer.putLong(this.requestID);
        byte hasError = this.errorOccurred ? (byte)1 : (byte)0;
        buffer.put(hasError);
        buffer.flip();
        return buffer.array();
    }

    /**
     * create a Message object from the network payload bytes
     *
     * @param networkPayload is the network payload
     */
    public MessageHeader(byte[] networkPayload) {
        this.networkPayload = networkPayload;
        ByteBuffer buffer = ByteBuffer.wrap(this.networkPayload);
        buffer.clear();
        this.messageType = MessageType.getType(buffer.getChar());
        long mostSigBits = buffer.getLong();
        long leastSigBits = buffer.getLong();
        this.fileID = new UUID(mostSigBits, leastSigBits);
        this.contentLength = buffer.getLong();
        this.requestID = buffer.getLong();
        this.errorOccurred = buffer.get() == (byte) 1;
    }

    @Override
    public String toString(){
        if(this.stringRepresentation == null){
            StringBuilder builder = new StringBuilder();
            builder.append("Message Type: ");
            builder.append(getMessageType().name());
            builder.append("\nFile ID: ");
            builder.append(getFileID());
            builder.append("\nContent Length: ");
            builder.append(getContentLength());
            builder.append("\nRequest ID: ");
            builder.append(getRequestID());
            builder.append("\nError Occurred: ");
            builder.append(getErrorOccurred());
            this.stringRepresentation = builder.toString();
        }
        return this.stringRepresentation;
    }
}