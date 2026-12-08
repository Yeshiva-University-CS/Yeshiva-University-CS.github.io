package yu.cs.capstone.v1;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.UUID;

public class Utils {

    public static int hashFunction(UUID fileUUID) {
        return Math.abs(fileUUID.hashCode() % ServerRing.RANGE);
    }

    public static int hashFunction(String fileID) {
        UUID fileUUID = UUID.fromString(fileID);
        return hashFunction(fileUUID);
    }

    /**
     * Transfers n bytes from the input stream to the output stream
     *
     * @param in the input stream to read from
     * @param out the output stream to write to
     * @param n the number of bytes to transfer
     * @throws IOException
     */
    public static void transferBytes(InputStream in, OutputStream out, long n) throws IOException {
        byte[] buffer = new byte[1024];
        int bytesRead;
        while ((bytesRead = in.read(buffer)) != -1) {
            out.write(buffer, 0, bytesRead);
            n -= bytesRead;
            if (n <= 0) break;
        }
        out.flush();
    }

}
