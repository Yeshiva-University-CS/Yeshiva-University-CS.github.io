package yu.cs.capstone.v1.DataRouter;

import jakarta.servlet.http.HttpServletRequest;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

import java.io.*;
import java.util.concurrent.ExecutionException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@RestController
public class MockS3Controller {
    @Autowired
    private DataRouter dataRouter;

    private static final Logger logger = LogManager.getLogger();

    @PutMapping("/{bucket}/{key}")
    public ResponseEntity<String> putObject(@PathVariable String bucket, @PathVariable String key, HttpServletRequest request) {
        logger.info("Received put request —— bucket: {}, key: {}", bucket, key);
        String decodedLengthHeader = request.getHeader("x-amz-decoded-content-length");

        try {
            if (decodedLengthHeader != null) {
                return handleMultipartUpload(bucket, key, request);
            } else {
                // The request is a single part upload
                int contentLength = Integer.parseInt(request.getHeader("content-length"));
                return dataRouter.handlePut(bucket, key, contentLength, request.getInputStream()).get();
            }
        } catch (IOException e) {
            return new ResponseEntity<>("Error: " + e.getMessage(), HttpStatus.INTERNAL_SERVER_ERROR);
        } catch (ExecutionException | InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    private ResponseEntity<String> handleMultipartUpload(String bucket, String key, HttpServletRequest request)
            throws ExecutionException, InterruptedException, IOException {
        // The request is a multipart upload
        logger.debug("Multipart upload detected");
        int contentLength = Integer.parseInt(request.getHeader("x-amz-decoded-content-length"));

        // Save the file
        try (BufferedInputStream inputStream = new BufferedInputStream(request.getInputStream());
             PipedOutputStream pos = new PipedOutputStream();
             PipedInputStream pis = new PipedInputStream(pos)) {

            var result = dataRouter.handlePut(bucket, key, contentLength, pis);

            Pattern pattern = Pattern.compile("([0-9a-fA-F]+);chunk-signature=[0-9a-fA-F]+\r\n");
            String line;

            while (!(line = readLine(inputStream)).isEmpty()) {
                Matcher matcher = pattern.matcher(line);
                if (matcher.matches()) {
                    int chunkSize = Integer.parseInt(matcher.group(1), 16);
                    logger.debug("Reading chunk — size: {}", chunkSize);
                    if (chunkSize == 0) {
                        break;
                    }
                    byte[] buffer = inputStream.readNBytes(chunkSize);
                    pos.write(buffer);
                    // Read the trailing \r\n after the chunk data
                    inputStream.read(new byte[2]);
                }
            }
            pos.close();

            return result.get();
        }
    }

    private String readLine(InputStream inputStream) throws IOException {
        StringBuilder sb = new StringBuilder();
        int c;
        while ((c = inputStream.read()) != -1) {
            sb.append((char) c);
            if (c == '\n') {
                break;
            }
        }
        return sb.toString();
    }


    @GetMapping("/{bucket}/{key}")
    public ResponseEntity<StreamingResponseBody> getObject(@PathVariable String bucket, @PathVariable String key) {
        logger.info("Received get request —— bucket: {}, key: {}", bucket, key);

        // Check if the bucket exists
        if (!dataRouter.objectExists(bucket, key)) {
            logger.info("Requested file does not exist —— bucket: {}, key: {}", bucket, key);
            return new ResponseEntity<>(HttpStatus.NOT_FOUND);
        }

        StreamingResponseBody stream = dataRouter.handleGet(bucket, key);

        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .body(stream);
    }
}