package com.github.koop.queryprocessor.gateway;

import com.github.koop.queryprocessor.gateway.StorageServices.StorageResult;
import com.github.koop.queryprocessor.gateway.StorageServices.StorageService;
import com.github.koop.queryprocessor.gateway.StorageServices.StorageService.ObjectSummary;
import com.github.koop.queryprocessor.processor.MultipartUploadResult;
import io.javalin.Javalin;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.core.ResponseBytes;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.core.sync.ResponseTransformer;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.*;

import java.io.ByteArrayInputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * S3 SDK Compatibility Tests V2 for the API Gateway (No-ETag Version).
 *
 * These tests use the official AWS SDK v2 S3 client pointed at a locally running
 * Javalin server to verify that the gateway behaves like a real S3-compatible
 * endpoint from the SDK's perspective, completely omitting ETag usage.
 */
@ExtendWith(MockitoExtension.class)
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class S3Test {

    @Mock
    private StorageService mockStorage;

    private Javalin app;
    private S3Client s3;
    private int port;

    // Fixed test constants
    private static final String BUCKET = "test-bucket";
    private static final String KEY = "test-object.txt";
    private static final String CONTENT = "Hello from S3 SDK without ETags!";
    private static final byte[] CONTENT_BYTES = CONTENT.getBytes(StandardCharsets.UTF_8);

    static java.util.logging.Level originalRootLevel;
    static java.util.logging.Level originalMainLevel;
    static java.util.logging.Handler[] rootHandlers;
    static java.util.logging.Level[] originalHandlerLevels;

    @BeforeAll
    static void setUpLogging() {
        java.util.logging.Logger logger = java.util.logging.Logger.getLogger(com.github.koop.queryprocessor.gateway.Main.class.getName());
        java.util.logging.Logger rootLogger = java.util.logging.Logger.getLogger("");
        originalMainLevel = logger.getLevel();
        originalRootLevel = rootLogger.getLevel();
        rootHandlers = rootLogger.getHandlers();
        originalHandlerLevels = new java.util.logging.Level[rootHandlers.length];
        for (int i = 0; i < rootHandlers.length; i++) {
            originalHandlerLevels[i] = rootHandlers[i].getLevel();
        }

        logger.setLevel(java.util.logging.Level.OFF);
        rootLogger.setLevel(java.util.logging.Level.WARNING);
        for (java.util.logging.Handler handler : rootHandlers) {
            handler.setLevel(java.util.logging.Level.WARNING);
        }
    }

    @AfterAll
    static void restoreLogging() {
        java.util.logging.Logger logger = java.util.logging.Logger.getLogger(com.github.koop.queryprocessor.gateway.Main.class.getName());
        java.util.logging.Logger rootLogger = java.util.logging.Logger.getLogger("");
        logger.setLevel(originalMainLevel);
        rootLogger.setLevel(originalRootLevel);
        for (int i = 0; i < rootHandlers.length; i++) {
            rootHandlers[i].setLevel(originalHandlerLevels[i]);
        }
    }

    @BeforeEach
    void setUp() {
        // Start the Javalin app on a random port
        app = Main.createApp(mockStorage).start(0);
        port = app.port();

        s3 = S3Client.builder()
                .endpointOverride(URI.create("http://localhost:" + port))
                .credentialsProvider(StaticCredentialsProvider.create(
                        AwsBasicCredentials.create("fake-access-key", "fake-secret-key")))
                .region(Region.US_EAST_1)
                .serviceConfiguration(software.amazon.awssdk.services.s3.S3Configuration.builder()
                        .pathStyleAccessEnabled(true)
                        .chunkedEncodingEnabled(false)
                        .build())
                .build();
    }

    @AfterEach
    void tearDown() {
        if (s3 != null) s3.close();
        if (app != null) app.stop();
    }

    // ===================== HEALTH CHECK =====================

    @Test
    @Order(1)
    void healthEndpoint_isReachable() {
        assertTrue(port > 0, "App should have started on a valid port");
    }

    @Test
    @Order(1)
    void healthEndpoint_includesNodeStatus() throws Exception {
        // Spin up a separate app instance with a tracker pre-populated so we can
        // verify the /health body includes the storage-node summary line.
        com.github.koop.queryprocessor.processor.NodeHealthTracker tracker =
                new com.github.koop.queryprocessor.processor.NodeHealthTracker();
        java.net.InetSocketAddress healthyNode = new java.net.InetSocketAddress("10.0.0.1", 8080);
        java.net.InetSocketAddress suspectNode = new java.net.InetSocketAddress("10.0.0.2", 8080);
        java.net.InetSocketAddress downNode    = new java.net.InetSocketAddress("10.0.0.3", 8080);
        tracker.recordSuccess(healthyNode);
        tracker.recordFailure(suspectNode);                           // SUSPECT
        tracker.recordFailure(downNode); tracker.recordFailure(downNode); // DOWN

        Javalin healthApp = Main.createApp(mockStorage, tracker).start(0);
        try {
            int healthPort = healthApp.port();
            java.net.http.HttpClient http = java.net.http.HttpClient.newHttpClient();
            java.net.http.HttpResponse<String> resp = http.send(
                    java.net.http.HttpRequest.newBuilder()
                            .uri(URI.create("http://localhost:" + healthPort + "/health"))
                            .GET().build(),
                    java.net.http.HttpResponse.BodyHandlers.ofString());

            assertEquals(200, resp.statusCode());
            String body = resp.body();
            assertTrue(body.contains("API Gateway is healthy!"),
                    "Body should include the gateway-health prefix: " + body);
            assertTrue(body.contains("1 healthy"), "Expected '1 healthy' in: " + body);
            assertTrue(body.contains("1 suspect"), "Expected '1 suspect' in: " + body);
            assertTrue(body.contains("1 down"),    "Expected '1 down' in: "    + body);
        } finally {
            healthApp.stop();
        }
    }

    // ===================== PUT OBJECT =====================

    @Test
    @Order(2)
    void sdkPutObject_returns200_noException() throws Exception {
        when(mockStorage.putObject(anyString(), anyString(), any(), anyLong())).thenReturn(StorageResult.success());

        assertDoesNotThrow(() ->
                s3.putObject(
                        PutObjectRequest.builder()
                                .bucket(BUCKET)
                                .key(KEY)
                                .contentLength((long) CONTENT_BYTES.length)
                                .build(),
                        RequestBody.fromBytes(CONTENT_BYTES)
                )
        );
    }

    @Test
    @Order(3)
    void sdkPutObject_delegatesCorrectBucketAndKey_toStorageService() throws Exception {
        when(mockStorage.putObject(anyString(), anyString(), any(), anyLong())).thenReturn(StorageResult.success());

        s3.putObject(
                PutObjectRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .contentLength((long) CONTENT_BYTES.length)
                        .build(),
                RequestBody.fromBytes(CONTENT_BYTES)
        );

        verify(mockStorage).putObject(eq(BUCKET), eq(KEY), any(), anyLong());
    }

    @Test
    @Order(4)
    void sdkPutObject_fromFile_passesContentLengthToStorageService(@TempDir Path tempDir) throws Exception {
        Path tempFile = tempDir.resolve("upload.txt");
        Files.write(tempFile, CONTENT_BYTES);
        long expectedLength = Files.size(tempFile);

        when(mockStorage.putObject(anyString(), anyString(), any(), anyLong())).thenReturn(StorageResult.success());

        // Ensures the SDK maps the file size into Content-Length correctly, overriding chunking behavior if any
        s3.putObject(
                PutObjectRequest.builder()
                        .bucket(BUCKET)
                        .key("file-upload.txt")
                        .contentLength(expectedLength)
                        .build(),
                RequestBody.fromFile(tempFile)
        );

        // Verify that the exact file size was passed to the storage worker backend
        verify(mockStorage).putObject(eq(BUCKET), eq("file-upload.txt"), any(), eq(expectedLength));
    }

    @Test
    @Order(5)
    void sdkPutObject_storageThrows_raisesS3Exception() throws Exception {
        doThrow(new RuntimeException("disk full"))
                .when(mockStorage).putObject(anyString(), anyString(), any(), anyLong());

        assertThrows(S3Exception.class, () ->
                s3.putObject(
                        PutObjectRequest.builder()
                                .bucket(BUCKET)
                                .key(KEY)
                                .contentLength((long) CONTENT_BYTES.length)
                                .build(),
                        RequestBody.fromBytes(CONTENT_BYTES)
                )
        );
    }

    // ===================== GET OBJECT =====================

    @Test
    @Order(6)
    void sdkGetObject_returnsCorrectContent() throws Exception {
        when(mockStorage.getObject(BUCKET, KEY))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(CONTENT_BYTES), CONTENT_BYTES.length));

        ResponseBytes<GetObjectResponse> result = s3.getObject(
                GetObjectRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .build(),
                ResponseTransformer.toBytes()
        );

        assertArrayEquals(CONTENT_BYTES, result.asByteArray(),
                "SDK should receive exactly the bytes stored via the gateway");
    }

    @Test
    @Order(7)
    void sdkGetObject_notFound_throwsNoSuchKeyException() throws Exception {
        when(mockStorage.getObject(BUCKET, "missing-key")).thenReturn(null);

        NoSuchKeyException ex = assertThrows(NoSuchKeyException.class, () ->
                s3.getObject(
                        GetObjectRequest.builder()
                                .bucket(BUCKET)
                                .key("missing-key")
                                .build(),
                        ResponseTransformer.toBytes()
                )
        );

        assertEquals(404, ex.statusCode(),
                "NoSuchKeyException should carry the 404 status code");
    }

    @Test
    @Order(8)
    void sdkGetObject_storageThrows_raisesS3Exception() throws Exception {
        when(mockStorage.getObject(anyString(), anyString()))
                .thenThrow(new RuntimeException("network error"));

        S3Exception ex = assertThrows(S3Exception.class, () ->
                s3.getObject(
                        GetObjectRequest.builder().bucket(BUCKET).key(KEY).build(),
                        ResponseTransformer.toBytes()
                )
        );

        assertEquals(500, ex.statusCode());
    }

    @Test
    @Order(9)
    void sdkGetObject_delegatesCorrectBucketAndKey_toStorageService() throws Exception {
        byte[] data = "data".getBytes();
        when(mockStorage.getObject("videos", "clip.mp4"))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(data), data.length));

        s3.getObject(
                GetObjectRequest.builder().bucket("videos").key("clip.mp4").build(),
                ResponseTransformer.toBytes()
        );

        verify(mockStorage).getObject("videos", "clip.mp4");
    }

    @Test
    void sdkGetObject_emptyObject_returns200_withZeroBytes() throws Exception {
        when(mockStorage.getObject(BUCKET, "empty-object"))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(new byte[0]), 0));

        ResponseBytes<GetObjectResponse> response = s3.getObject(
                GetObjectRequest.builder()
                        .bucket(BUCKET)
                        .key("empty-object")
                        .build(),
                ResponseTransformer.toBytes()
        );

        assertEquals(0, response.asByteArray().length,
                "Legitimate empty objects must return 200 with a zero-byte body");
    }

    // ===================== DELETE OBJECT =====================

    @Test
    @Order(10)
    void sdkDeleteObject_returns204_noException() throws Exception {
        when(mockStorage.deleteObject(anyString(), anyString())).thenReturn(StorageResult.success());

        assertDoesNotThrow(() ->
                s3.deleteObject(DeleteObjectRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .build())
        );
    }

    @Test
    @Order(11)
    void sdkDeleteObject_delegatesCorrectBucketAndKey_toStorageService() throws Exception {
        when(mockStorage.deleteObject(anyString(), anyString())).thenReturn(StorageResult.success());

        s3.deleteObject(DeleteObjectRequest.builder()
                .bucket("videos")
                .key("old-clip.mp4")
                .build());

        verify(mockStorage).deleteObject("videos", "old-clip.mp4");
    }

    @Test
    @Order(12)
    void sdkDeleteObject_storageThrows_raisesS3Exception() throws Exception {
        doThrow(new RuntimeException("delete failed"))
                .when(mockStorage).deleteObject(anyString(), anyString());

        assertThrows(S3Exception.class, () ->
                s3.deleteObject(DeleteObjectRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .build())
        );
    }

    // ===================== FULL LIFECYCLE =====================

    @Test
    @Order(13)
    void sdkFullLifecycle_putGetDelete() throws Exception {
        byte[] data = "lifecycle-test-data".getBytes(StandardCharsets.UTF_8);

        when(mockStorage.putObject(anyString(), anyString(), any(), anyLong())).thenReturn(StorageResult.success());
        when(mockStorage.getObject(BUCKET, "lifecycle.bin"))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(data), data.length))
                .thenReturn(null);
        when(mockStorage.deleteObject(anyString(), anyString())).thenReturn(StorageResult.success());

        // PUT
        assertDoesNotThrow(() ->
                s3.putObject(
                        PutObjectRequest.builder().bucket(BUCKET).key("lifecycle.bin")
                                .contentLength((long) data.length).build(),
                        RequestBody.fromBytes(data)
                )
        );

        // GET
        ResponseBytes<GetObjectResponse> getResp = s3.getObject(
                GetObjectRequest.builder().bucket(BUCKET).key("lifecycle.bin").build(),
                ResponseTransformer.toBytes()
        );
        assertArrayEquals(data, getResp.asByteArray());

        // DELETE
        assertDoesNotThrow(() ->
                s3.deleteObject(DeleteObjectRequest.builder()
                        .bucket(BUCKET).key("lifecycle.bin").build())
        );

        // GET after delete
        assertThrows(NoSuchKeyException.class, () ->
                s3.getObject(
                        GetObjectRequest.builder().bucket(BUCKET).key("lifecycle.bin").build(),
                        ResponseTransformer.toBytes()
                )
        );
    }

    // ===================== CONTENT-TYPE & METADATA =====================

    @Test
    @Order(14)
    void sdkGetObject_contentType_isOctetStream() throws Exception {
        when(mockStorage.getObject(BUCKET, KEY))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(CONTENT_BYTES), CONTENT_BYTES.length));

        ResponseBytes<GetObjectResponse> result = s3.getObject(
                GetObjectRequest.builder().bucket(BUCKET).key(KEY).build(),
                ResponseTransformer.toBytes()
        );

        assertEquals("application/octet-stream", result.response().contentType(),
                "Gateway should return application/octet-stream for all objects");
    }

    @Test
    @Order(15)
    void sdkPutObject_largePayload_handledCorrectly() throws Exception {
        byte[] largeData = new byte[1024 * 1024]; // 1MB
        new java.util.Random().nextBytes(largeData);

        doAnswer(invocation -> {
            java.io.InputStream is = invocation.getArgument(2);
            is.readAllBytes();
            return null;
        }).when(mockStorage).putObject(anyString(), anyString(), any(), anyLong());

        assertDoesNotThrow(() ->
                s3.putObject(
                        PutObjectRequest.builder()
                                .bucket(BUCKET)
                                .key("large-file.bin")
                                .contentLength((long) largeData.length)
                                .build(),
                        RequestBody.fromBytes(largeData)
                )
        );

        verify(mockStorage).putObject(eq(BUCKET), eq("large-file.bin"), any(), anyLong());
    }

    @Test
    void sdkPutObject_fromInputStream_passesContentLengthToStorageService() throws Exception {
        byte[] streamData = "data from an input stream".getBytes(StandardCharsets.UTF_8);
        long expectedLength = streamData.length;

        when(mockStorage.putObject(anyString(), anyString(), any(), anyLong())).thenReturn(StorageResult.success());

        // Use RequestBody.fromInputStream and explicitly pass the length
        assertDoesNotThrow(() ->
                s3.putObject(
                        PutObjectRequest.builder()
                                .bucket(BUCKET)
                                .key("stream-upload.txt")
                                .build(),
                        RequestBody.fromInputStream(new ByteArrayInputStream(streamData), expectedLength)
                )
        );

        // Verify that the exact stream size was passed to the storage worker backend
        verify(mockStorage).putObject(eq(BUCKET), eq("stream-upload.txt"), any(), eq(expectedLength));
    }

    // ===================== BUCKET OPERATIONS =====================

    @Test
    @Order(16)
    void sdkCreateBucket_returns200_noException() throws Exception {
        when(mockStorage.createBucket(anyString())).thenReturn(StorageResult.success());

        assertDoesNotThrow(() ->
                s3.createBucket(CreateBucketRequest.builder()
                        .bucket(BUCKET)
                        .build())
        );
    }

    @Test
    @Order(17)
    void sdkCreateBucket_delegatesCorrectBucketName_toStorageService() throws Exception {
        when(mockStorage.createBucket(anyString())).thenReturn(StorageResult.success());

        s3.createBucket(CreateBucketRequest.builder().bucket("my-new-bucket").build());

        verify(mockStorage).createBucket("my-new-bucket");
    }

    @Test
    @Order(18)
    void sdkCreateBucket_storageThrows_raisesS3Exception() throws Exception {
        doThrow(new RuntimeException("bucket already exists"))
                .when(mockStorage).createBucket(anyString());

        assertThrows(S3Exception.class, () ->
                s3.createBucket(CreateBucketRequest.builder().bucket(BUCKET).build())
        );
    }

    @Test
    @Order(19)
    void sdkDeleteBucket_returns204_noException() throws Exception {
        when(mockStorage.deleteBucket(anyString())).thenReturn(StorageResult.success());

        assertDoesNotThrow(() ->
                s3.deleteBucket(DeleteBucketRequest.builder()
                        .bucket(BUCKET)
                        .build())
        );
    }

    @Test
    @Order(20)
    void sdkDeleteBucket_delegatesCorrectBucketName_toStorageService() throws Exception {
        when(mockStorage.deleteBucket(anyString())).thenReturn(StorageResult.success());

        s3.deleteBucket(DeleteBucketRequest.builder().bucket("old-bucket").build());

        verify(mockStorage).deleteBucket("old-bucket");
    }

    @Test
    @Order(21)
    void sdkHeadBucket_bucketExists_returns200() throws Exception {
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);

        assertDoesNotThrow(() ->
                s3.headBucket(HeadBucketRequest.builder().bucket(BUCKET).build())
        );
    }

    @Test
    @Order(22)
    void sdkHeadBucket_bucketMissing_throwsNoSuchBucketException() throws Exception {
        when(mockStorage.bucketExists("ghost-bucket")).thenReturn(false);

        NoSuchBucketException ex = assertThrows(NoSuchBucketException.class, () ->
                s3.headBucket(HeadBucketRequest.builder().bucket("ghost-bucket").build())
        );

        assertEquals(404, ex.statusCode());
    }

    @Test
    @Order(23)
    void sdkListObjects_emptyBucket_returnsZeroContents() throws Exception {
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), anyString(), anyInt()))
                .thenReturn(List.of());

        ListObjectsV2Response response = s3.listObjectsV2(
                ListObjectsV2Request.builder().bucket(BUCKET).build()
        );

        assertEquals(0, response.keyCount(), "Empty bucket should return keyCount=0");
        assertTrue(response.contents().isEmpty(), "Empty bucket should return no Contents entries");
    }

    @Test
    @Order(24)
    void sdkListObjects_withObjects_returnsCorrectKeys() throws Exception {
        // ETag is omitted from the ObjectSummary
        List<ObjectSummary> summaries = List.of(
                new ObjectSummary("file-a.txt", 100L, "2025-01-01T00:00:00Z"),
                new ObjectSummary("file-b.txt", 200L, "2025-01-02T00:00:00Z")
        );
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), anyString(), anyInt()))
                .thenReturn(summaries);

        ListObjectsV2Response response = s3.listObjectsV2(
                ListObjectsV2Request.builder().bucket(BUCKET).build()
        );

        assertEquals(2, response.keyCount());
        assertEquals("file-a.txt", response.contents().get(0).key());
        assertEquals("file-b.txt", response.contents().get(1).key());
    }

    @Test
    @Order(25)
    void sdkListObjects_passesPrefix_toStorageService() throws Exception {
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), eq("logs/"), anyInt()))
                .thenReturn(List.of());

        s3.listObjectsV2(ListObjectsV2Request.builder()
                .bucket(BUCKET)
                .prefix("logs/")
                .build());

        verify(mockStorage).listObjects(eq(BUCKET), eq("logs/"), anyInt());
    }

    @Test
    @Order(26)
    void sdkListObjects_keysDoNotIncludeBucketPrefix() throws Exception {
        // StorageWorkerService strips the "bucket/" prefix at the adapter layer.
        // Verify the gateway correctly passes through bucket-relative keys.
        List<ObjectSummary> summaries = List.of(
                new ObjectSummary("photo.jpg", 100L, "2025-01-01T00:00:00Z")
        );
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), anyString(), anyInt()))
                .thenReturn(summaries);

        ListObjectsV2Response response = s3.listObjectsV2(
                ListObjectsV2Request.builder().bucket(BUCKET).build()
        );

        assertEquals(1, response.keyCount());
        assertEquals("photo.jpg", response.contents().get(0).key(),
                "Key should not include the bucket prefix, but got: "
                        + response.contents().get(0).key());
    }

    @Test
    @Order(27)
    void sdkListObjects_keysWithSpecialCharsProduceValidXml() throws Exception {
        // Keys containing XML special characters (&, <, >) must be escaped in the
        // XML response. If not escaped, the AWS SDK's XML parser will fail.
        List<ObjectSummary> summaries = List.of(
                new ObjectSummary("a&b<c.txt", 50L, "2025-01-01T00:00:00Z")
        );
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), anyString(), anyInt()))
                .thenReturn(summaries);

        // This should NOT throw — if XML is invalid the SDK will throw S3Exception
        ListObjectsV2Response response = assertDoesNotThrow(() ->
                        s3.listObjectsV2(ListObjectsV2Request.builder().bucket(BUCKET).build()),
                "Keys with XML special characters should not break the XML response"
        );

        assertEquals(1, response.keyCount());
        assertEquals("a&b<c.txt", response.contents().get(0).key(),
                "Key with special chars should round-trip correctly through XML escaping");
    }

    @Test
    @Order(28)
    void sdkListObjects_maxKeysReflectedInResponse() throws Exception {
        // The XML builder hardcodes <MaxKeys>1000</MaxKeys> regardless of the
        // client's max-keys query parameter. The SDK should see the requested value.
        when(mockStorage.bucketExists(BUCKET)).thenReturn(true);
        when(mockStorage.listObjects(eq(BUCKET), anyString(), anyInt()))
                .thenReturn(List.of());

        ListObjectsV2Response response = s3.listObjectsV2(
                ListObjectsV2Request.builder()
                        .bucket(BUCKET)
                        .maxKeys(5)
                        .build()
        );

        assertEquals(5, response.maxKeys(),
                "MaxKeys in response should reflect the client's requested value, not hardcoded 1000");
    }

    @Test
    @Order(284)
    void sdkListObjects_bucketMissing_throwsNoSuchBucketException() throws Exception {
        // The storage node deliberately does NOT 404 on a missing bucket during listing
        // (bucket metadata only lives on the bucket's hash-partition, so most SNs would
        // spuriously 404 even when the bucket exists). The gateway is the single layer
        // that enforces NoSuchBucket semantics.
        when(mockStorage.bucketExists("ghost-bucket")).thenReturn(false);

        NoSuchBucketException ex = assertThrows(NoSuchBucketException.class, () ->
                s3.listObjectsV2(ListObjectsV2Request.builder().bucket("ghost-bucket").build())
        );

        assertEquals(404, ex.statusCode());
        verify(mockStorage, never()).listObjects(anyString(), anyString(), anyInt());
    }

    // ===================== LIST BUCKETS =====================

    @Test
    @Order(38)
    void sdkListBuckets_emptyList_returnsNoBuckets() throws Exception {
        when(mockStorage.listBuckets()).thenReturn(List.of());

        ListBucketsResponse response = s3.listBuckets();

        assertTrue(response.buckets().isEmpty(), "Empty storage should return no buckets");
    }

    @Test
    @Order(39)
    void sdkListBuckets_withBuckets_returnsCorrectNames() throws Exception {
        when(mockStorage.listBuckets()).thenReturn(List.of("alpha", "beta", "gamma"));

        ListBucketsResponse response = s3.listBuckets();

        List<String> names = response.buckets().stream()
                .map(software.amazon.awssdk.services.s3.model.Bucket::name)
                .toList();
        assertEquals(List.of("alpha", "beta", "gamma"), names);
    }

    @Test
    @Order(40)
    void sdkListBuckets_delegatesTo_storageService() throws Exception {
        when(mockStorage.listBuckets()).thenReturn(List.of());

        s3.listBuckets();

        verify(mockStorage).listBuckets();
    }

    @Test
    @Order(41)
    void sdkListBuckets_storageThrows_raisesS3Exception() throws Exception {
        doThrow(new RuntimeException("backend error"))
                .when(mockStorage).listBuckets();

        assertThrows(S3Exception.class, () -> s3.listBuckets());
    }

    @Test
    @Order(42)
    void sdkListBuckets_storageThrowsUnsupported_returns501() throws Exception {
        doThrow(new UnsupportedOperationException("not implemented"))
                .when(mockStorage).listBuckets();

        S3Exception ex = assertThrows(S3Exception.class, () -> s3.listBuckets());
        assertEquals(501, ex.statusCode());
    }

    @Test
    @Order(43)
    void buildListBucketsXml_containsOwnerAndBucketEntries() {
        String xml = Main.buildListBucketsXml(List.of("my-bucket", "other-bucket"));

        assertTrue(xml.contains("<ID>koop-admin</ID>"), "XML should include owner ID");
        assertTrue(xml.contains("<DisplayName>koop-admin</DisplayName>"), "XML should include owner display name");
        assertTrue(xml.contains("<Name>my-bucket</Name>"), "XML should include first bucket name");
        assertTrue(xml.contains("<Name>other-bucket</Name>"), "XML should include second bucket name");
        assertTrue(xml.contains("<CreationDate>1970-01-01T00:00:00.000Z</CreationDate>"),
                "XML should include creation date");
    }

    @Test
    @Order(44)
    void buildListBucketsXml_emptyList_containsEmptyBucketsElement() {
        String xml = Main.buildListBucketsXml(List.of());

        assertTrue(xml.contains("<Buckets>"), "XML should have a Buckets element");
        assertFalse(xml.contains("<Name>"), "Empty bucket list should have no Name elements");
    }

    @Test
    @Order(45)
    void buildListBucketsXml_bucketNameWithSpecialChars_isEscaped() {
        String xml = Main.buildListBucketsXml(List.of("a&b<c"));

        assertFalse(xml.contains("<Name>a&b<c</Name>"), "Special chars must be escaped");
        assertTrue(xml.contains("<Name>a&amp;b&lt;c</Name>"), "Special chars must be XML-escaped");
    }

    // ===================== MULTIPART UPLOAD =====================

    @Test
    @Order(29)
    void sdkCreateMultipartUpload_returnsUploadId() throws Exception {
        when(mockStorage.initiateMultipartUpload(BUCKET, KEY)).thenReturn("upload-id-xyz");

        CreateMultipartUploadResponse response = s3.createMultipartUpload(
                CreateMultipartUploadRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .build()
        );

        assertNotNull(response.uploadId(), "SDK should receive and expose the uploadId");
        assertEquals("upload-id-xyz", response.uploadId());
    }

    @Test
    @Order(30)
    void sdkCreateMultipartUpload_delegatesCorrectBucketAndKey_toStorageService() throws Exception {
        when(mockStorage.initiateMultipartUpload(anyString(), anyString())).thenReturn("upload-id-xyz");

        s3.createMultipartUpload(CreateMultipartUploadRequest.builder()
                .bucket("videos")
                .key("movie.mp4")
                .build());

        verify(mockStorage).initiateMultipartUpload("videos", "movie.mp4");
    }

    @Test
    @Order(31)
    void sdkUploadPart_completesWithoutException() throws Exception {
        byte[] partData = new byte[5 * 1024 * 1024];
        doAnswer(invocation -> {
            java.io.InputStream is = invocation.getArgument(4);
            is.readAllBytes();
            return MultipartUploadResult.success();
        }).when(mockStorage).uploadPart(eq(BUCKET), eq(KEY), eq("upload-id-xyz"),
                eq(1), any(), anyLong());

        assertDoesNotThrow(() ->
                s3.uploadPart(
                        UploadPartRequest.builder()
                                .bucket(BUCKET)
                                .key(KEY)
                                .uploadId("upload-id-xyz")
                                .partNumber(1)
                                .contentLength((long) partData.length)
                                .build(),
                        RequestBody.fromBytes(partData)
                )
        );
    }

    @Test
    @Order(32)
    void sdkUploadPart_delegatesCorrectArgs_toStorageService() throws Exception {
        byte[] partData = new byte[5 * 1024 * 1024];
        doAnswer(invocation -> {
            java.io.InputStream is = invocation.getArgument(4);
            is.readAllBytes();
            return MultipartUploadResult.success();
        }).when(mockStorage).uploadPart(anyString(), anyString(), anyString(), anyInt(), any(), anyLong());

        s3.uploadPart(
                UploadPartRequest.builder()
                        .bucket(BUCKET).key(KEY)
                        .uploadId("upload-id-xyz")
                        .partNumber(2)
                        .contentLength((long) partData.length)
                        .build(),
                RequestBody.fromBytes(partData)
        );

        verify(mockStorage).uploadPart(eq(BUCKET), eq(KEY), eq("upload-id-xyz"),
                eq(2), any(), anyLong());
    }

    @Test
    @Order(33)
    void sdkCompleteMultipartUpload_completesWithoutException() throws Exception {
        when(mockStorage.completeMultipartUpload(eq(BUCKET), eq(KEY), eq("upload-id-xyz"), anyList()))
                .thenReturn(MultipartUploadResult.success());

        CompletedPart sdkPart = CompletedPart.builder().partNumber(1).build();

        assertDoesNotThrow(() ->
                s3.completeMultipartUpload(
                        CompleteMultipartUploadRequest.builder()
                                .bucket(BUCKET)
                                .key(KEY)
                                .uploadId("upload-id-xyz")
                                .multipartUpload(CompletedMultipartUpload.builder()
                                        .parts(sdkPart)
                                        .build())
                                .build()
                )
        );
    }

    @Test
    @Order(34)
    void sdkCompleteMultipartUpload_delegatesCorrectUploadIdAndParts_toStorageService() throws Exception {
        when(mockStorage.completeMultipartUpload(anyString(), anyString(), anyString(), anyList()))
                .thenReturn(MultipartUploadResult.success());

        CompletedPart part1 = CompletedPart.builder().partNumber(1).build();
        CompletedPart part2 = CompletedPart.builder().partNumber(2).build();

        s3.completeMultipartUpload(CompleteMultipartUploadRequest.builder()
                .bucket(BUCKET).key(KEY)
                .uploadId("upload-id-xyz")
                .multipartUpload(CompletedMultipartUpload.builder().parts(part1, part2).build())
                .build());

        verify(mockStorage).completeMultipartUpload(
                eq(BUCKET), eq(KEY), eq("upload-id-xyz"),
                argThat(parts ->
                        parts.size() == 2
                                && parts.get(0).partNumber() == 1
                                && parts.get(1).partNumber() == 2
                )
        );
    }

    @Test
    @Order(35)
    void sdkAbortMultipartUpload_returns204_noException() throws Exception {
        when(mockStorage.abortMultipartUpload(anyString(), anyString(), anyString()))
                .thenReturn(MultipartUploadResult.success());

        assertDoesNotThrow(() ->
                s3.abortMultipartUpload(AbortMultipartUploadRequest.builder()
                        .bucket(BUCKET)
                        .key(KEY)
                        .uploadId("upload-id-xyz")
                        .build())
        );
    }

    @Test
    @Order(36)
    void sdkAbortMultipartUpload_delegatesCorrectArgs_toStorageService() throws Exception {
        when(mockStorage.abortMultipartUpload(anyString(), anyString(), anyString()))
                .thenReturn(MultipartUploadResult.success());

        s3.abortMultipartUpload(AbortMultipartUploadRequest.builder()
                .bucket(BUCKET).key(KEY)
                .uploadId("upload-id-xyz")
                .build());

        verify(mockStorage).abortMultipartUpload(BUCKET, KEY, "upload-id-xyz");
    }

    // ===================== MULTIPART FULL LIFECYCLE =====================

    @Test
    @Order(37)
    void sdkMultipartLifecycle_initiateUploadCompleteThenGet() throws Exception {
        String uploadId = "lifecycle-upload-id";
        byte[] part1 = new byte[5 * 1024 * 1024];
        byte[] part2 = "final-chunk".getBytes(StandardCharsets.UTF_8);

        when(mockStorage.initiateMultipartUpload(BUCKET, KEY)).thenReturn(uploadId);
        doAnswer(invocation -> {
            java.io.InputStream is = invocation.getArgument(4);
            is.readAllBytes();
            return MultipartUploadResult.success();
        }).when(mockStorage).uploadPart(eq(BUCKET), eq(KEY), eq(uploadId), eq(1), any(), anyLong());
        doAnswer(invocation -> {
            java.io.InputStream is = invocation.getArgument(4);
            is.readAllBytes();
            return MultipartUploadResult.success();
        }).when(mockStorage).uploadPart(eq(BUCKET), eq(KEY), eq(uploadId), eq(2), any(), anyLong());
        when(mockStorage.completeMultipartUpload(eq(BUCKET), eq(KEY), eq(uploadId), anyList()))
                .thenReturn(MultipartUploadResult.success());

        byte[] assembled = "assembled".getBytes(StandardCharsets.UTF_8);
        when(mockStorage.getObject(BUCKET, KEY))
                .thenReturn(new StorageService.GetObjectResult(new ByteArrayInputStream(assembled), assembled.length));

        // Step 1: initiate
        CreateMultipartUploadResponse initResp = s3.createMultipartUpload(
                CreateMultipartUploadRequest.builder().bucket(BUCKET).key(KEY).build()
        );
        assertEquals(uploadId, initResp.uploadId());

        // Step 2: upload parts
        s3.uploadPart(
                UploadPartRequest.builder().bucket(BUCKET).key(KEY)
                        .uploadId(uploadId).partNumber(1).contentLength((long) part1.length).build(),
                RequestBody.fromBytes(part1)
        );
        s3.uploadPart(
                UploadPartRequest.builder().bucket(BUCKET).key(KEY)
                        .uploadId(uploadId).partNumber(2).contentLength((long) part2.length).build(),
                RequestBody.fromBytes(part2)
        );

        // Step 3: complete (ETags omitted from parts)
        assertDoesNotThrow(() ->
                s3.completeMultipartUpload(
                        CompleteMultipartUploadRequest.builder()
                                .bucket(BUCKET).key(KEY).uploadId(uploadId)
                                .multipartUpload(CompletedMultipartUpload.builder().parts(
                                        CompletedPart.builder().partNumber(1).build(),
                                        CompletedPart.builder().partNumber(2).build()
                                ).build())
                                .build()
                )
        );

        // Step 4: verify assembled object is retrievable
        ResponseBytes<GetObjectResponse> getResp = s3.getObject(
                GetObjectRequest.builder().bucket(BUCKET).key(KEY).build(),
                ResponseTransformer.toBytes()
        );
        assertNotNull(getResp.asByteArray());
    }
}