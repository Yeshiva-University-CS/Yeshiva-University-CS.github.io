import edu.yu.capstone.T2.backend.TransactionDetails;
import edu.yu.capstone.T2.backend.TransactionImpl;
import edu.yu.capstone.T2.backend.TransactionType;
import org.junit.jupiter.api.Test;

import java.io.IOException;

import static org.junit.jupiter.api.Assertions.*;

public class testTransaction {

    @Test
    public void testNormalSerializationDeserialization() throws IOException {
        TransactionDetails original = new TransactionDetails(1, 100, 50, TransactionType.BUY, 200, 123456L);
        byte[] serialized = original.serialize();
        TransactionDetails deserialized = TransactionDetails.deserialize(serialized);

        assertNotNull(deserialized);
        assertEquals(original.getClientID(), deserialized.getClientID());
        assertEquals(original.getStockID(), deserialized.getStockID());
        assertEquals(original.getStockAmount(), deserialized.getStockAmount());
        assertEquals(original.getTransactionType(), deserialized.getTransactionType());
        assertEquals(original.getDollarValue(), deserialized.getDollarValue());
        assertEquals(original.getTransactionID(), deserialized.getTransactionID());
    }

    @Test
    public void testDeserializationInvalidData() throws IOException {
        byte[] invalidData = new byte[0];
        assertThrows(
                IllegalStateException.class,
                () -> TransactionDetails.deserialize(invalidData)
        );

    }

    @Test
    public void testBoundaryValuesSerializationDeserialization() {
        TransactionDetails original = new TransactionDetails(Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, TransactionType.SELL, Integer.MAX_VALUE, Long.MAX_VALUE);
        byte[] serialized = original.serialize();
        TransactionDetails deserialized = TransactionDetails.deserialize(serialized);

        assertNotNull(deserialized);
        assertEquals(original.getClientID(), deserialized.getClientID());
        assertEquals(original.getStockID(), deserialized.getStockID());
        assertEquals(original.getStockAmount(), deserialized.getStockAmount());
        assertEquals(original.getTransactionType(), deserialized.getTransactionType());
        assertEquals(original.getDollarValue(), deserialized.getDollarValue());
        assertEquals(original.getTransactionID(), deserialized.getTransactionID());
    }

    @Test
    public void testConsistencyOverMultipleOperations() throws IOException {
        TransactionImpl original = new TransactionImpl(1, 100, 50, TransactionType.BUY, 200, 123456L);
        byte[] serialized = original.serialize();
        TransactionDetails deserialized1 = TransactionImpl.deserialize(serialized);
        byte[] reserialized = deserialized1.serialize();
        TransactionDetails deserialized2 = TransactionImpl.deserialize(reserialized);

        assertEquals(deserialized1.getClientID(), deserialized2.getClientID());
        assertEquals(deserialized1.getStockID(), deserialized2.getStockID());
        // Repeat for all fields...
    }

    // Additional test cases can be implemented similarly
}
