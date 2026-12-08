package com.github.koop.queryprocessor.processor;

import com.github.koop.queryprocessor.gateway.StorageServices.StorageService;
import com.github.koop.queryprocessor.processor.cache.CacheClient;
import com.github.koop.queryprocessor.processor.cache.MultipartUploadSession;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Orchestrates multipart-upload lifecycle using StorageWorker + cache state.
 *
 * <p><b>Completion flow:</b> Upon completion, instead of materializing the full
 * object, a manifest (MultipartCommitMessage) is sent to storage nodes listing
 * all part numbers. The individual erasure-coded parts remain in storage unchanged.
 * Reconstruction happens on read, avoiding the I/O cost of assembly on write.
 */
public class MultipartUploadManager {

    private static final Logger logger = LogManager.getLogger(MultipartUploadManager.class);

    private final StorageWorker storageWorker;
    private final CacheClient cache;

    public MultipartUploadManager(StorageWorker storageWorker, CacheClient cache) {
        this.storageWorker = storageWorker;
        this.cache = cache;
    }

    public String initiateMultipartUpload(String bucket, String key) {
        String uploadId = UUID.randomUUID().toString();
        logger.trace("initiateMultipartUpload: bucket={} key={} uploadId={}", bucket, key, uploadId);
        MultipartUploadSession session = new MultipartUploadSession(
                uploadId,
                bucket,
                key,
                MultipartUploadSession.UploadStatus.ACTIVE);

        cache.put(MultipartUploadSession.sessionKey(uploadId), session.serialize());
        cache.setCreate(MultipartUploadSession.partsKey(uploadId));
        return uploadId;
    }

    /**
     * Uploads a single part of an in-progress multipart upload.
     *
     * <p>Ordering: the part number is atomically reserved in the cache's parts set
     * via {@link CacheClient#setAddIfAbsent} before any shard data is written, then
     * the part bytes are streamed to storage nodes. On storage failure or a
     * concurrent abort the reservation is rolled back (and any successfully
     * stored shard is best-effort deleted). Part data itself is never cached —
     * only the reservation flag and, on success, the part's byte size.
     */
    public MultipartUploadResult uploadPart(String bucket, String key, String uploadId,
                             int partNumber, InputStream data, long length)
            {
        MultipartUploadSession session = findSession(uploadId);
        if (session == null) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.NOT_FOUND,
                    "No such upload: " + uploadId);
        }

        MultipartUploadResult mismatch = rejectSessionTargetMismatch(session, bucket, key, uploadId);
        if (mismatch != null) {
            return mismatch;
        }

        if (session.status() != MultipartUploadSession.UploadStatus.ACTIVE) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " is not ACTIVE (status=" + session.status() + ")");
        }

        String partsKey = MultipartUploadSession.partsKey(uploadId);
        String partMember = String.valueOf(partNumber);

        // Atomically reserve this part number in an existing parts set.
        // Returns false if the upload was aborted (set deleted) or if this
        // part number was already uploaded.
        if (!cache.setAddIfAbsent(partsKey, partMember)) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                "Part " + partNumber + " already uploaded for upload " + uploadId);
        }

        String sessionBucket = session.bucket();
        String sessionKey = session.key();
        String partStorageKey = MultipartUploadSession.partStorageKey(sessionBucket, sessionKey, uploadId, partNumber);
        logger.trace("uploadPart: bucket={} key={} uploadId={} partNumber={} length={} storageKey={}",
                bucket, key, uploadId, partNumber, length, partStorageKey);
        boolean stored;
        try {
            stored = storageWorker.put(UUID.randomUUID(), sessionBucket, partStorageKey, length, data);
        } catch (Exception e) {
            logger.error("uploadPart storage exception: bucket={} key={} uploadId={} partNumber={}", bucket, key, uploadId, partNumber, e);
            cache.setRemove(partsKey, partMember);
            return MultipartUploadResult.failure(MultipartUploadResult.Status.STORAGE_FAILURE,
                    "Exception storing part " + partNumber + " for upload " + uploadId);
        }
        if (!stored) {
            logger.error("uploadPart storage failure (quorum not reached): bucket={} key={} uploadId={} partNumber={}", bucket, key, uploadId, partNumber);
            cache.setRemove(partsKey, partMember);
            return MultipartUploadResult.failure(MultipartUploadResult.Status.STORAGE_FAILURE,
                    "Failed to store part " + partNumber + " for upload " + uploadId);
        }

        if (!cache.exists(MultipartUploadSession.sessionKey(uploadId))) {
            cache.setRemove(partsKey, partMember);
            // Best effort to remove the orphaned shard
            try {
                storageWorker.delete(UUID.randomUUID(), sessionBucket, partStorageKey);
            } catch (Exception e) {
                logger.warn("uploadPart cleanup failed for orphaned shard: storageKey={} uploadId={}", partStorageKey, uploadId, e);
            }
            return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " is no longer ACTIVE");
        }

        cache.put(MultipartUploadSession.partSizeKey(uploadId, partNumber), String.valueOf(length));
        return MultipartUploadResult.success();
    }

    /**
     * Finalizes an in-progress multipart upload.
     * 
     * Instead of materializing the full object, this sends a manifest to the
     * storage nodes (via pub/sub) listing all part numbers. The parts remain
     * as individual erasure-coded shards in storage; reconstruction happens on
     * read. This avoids the I/O cost of assembly on write.
     */
    public MultipartUploadResult completeMultipartUpload(String bucket, String key, String uploadId,
                                          List<StorageService.CompletedPart> parts)
            {
        MultipartUploadSession session = findSession(uploadId);
        if (session == null) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.NOT_FOUND,
                    "No such upload: " + uploadId);
        }

        MultipartUploadResult mismatch = rejectSessionTargetMismatch(session, bucket, key, uploadId);
        if (mismatch != null) {
            return mismatch;
        }

        if (session.status() != MultipartUploadSession.UploadStatus.ACTIVE) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " is not ACTIVE (status=" + session.status() + ")");
        }

        String partsKey = MultipartUploadSession.partsKey(uploadId);
        if (!cache.setExists(partsKey)) {
            return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " was aborted");
        }

        Set<String> uploadedParts = cache.setMembers(partsKey);
        for (StorageService.CompletedPart part : parts) {
            String partMember = String.valueOf(part.partNumber());
            if (!uploadedParts.contains(partMember)) {
                return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                        "Part " + part.partNumber() + " was not uploaded for upload " + uploadId);
            }
        }

        String sessionBucket = session.bucket();
        String sessionKey = session.key();
        List<Integer> sortedPartNumbers = sortedUniquePartNumbers(parts);

        // Validate all part sizes are available (needed for potential reconstruction on read)
        for (int partNumber : sortedPartNumbers) {
            String sizeValue = cache.get(MultipartUploadSession.partSizeKey(uploadId, partNumber));
            if (sizeValue == null) {
                return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                        "Missing cached size for part " + partNumber + " of upload " + uploadId);
            }
            try {
                Long.parseLong(sizeValue);
            } catch (NumberFormatException e) {
                return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT,
                        "Invalid cached size for part " + partNumber + " of upload " + uploadId);
            }
        }

        if (!transitionToCompleting(uploadId)) {
            return MultipartUploadResult.failure(
                    MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " is not ACTIVE");
        }

        if (!isCompletingForTarget(uploadId, sessionBucket, sessionKey)) {
            return MultipartUploadResult.failure(
                MultipartUploadResult.Status.CONFLICT,
                "Upload " + uploadId + " was aborted");
        }
        long totalSize = 0;
        for (int partNumber : sortedPartNumbers) {
            String sizeValue = cache.get(MultipartUploadSession.partSizeKey(uploadId, partNumber));
            if (sizeValue == null) {
                return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT, "Missing cached size");
            }
            try {
                totalSize += Long.parseLong(sizeValue);
            } catch (NumberFormatException e) {
                return MultipartUploadResult.failure(MultipartUploadResult.Status.CONFLICT, "Invalid cached size");
            }
        }

        // Build the chunk list using actual storage keys for each part.
        // handleMultipartGet() uses these as routing keys to fetch individual
        // part shards, so they MUST be the same keys used in uploadPart().
        List<String> chunkKeys = new ArrayList<>();
        for (int partNum : sortedPartNumbers) {
            chunkKeys.add(sessionBucket + "/" + MultipartUploadSession.partStorageKey(
                    sessionBucket, sessionKey, uploadId, partNum));
        }

        logger.trace("completeMultipartUpload: bucket={} key={} uploadId={} parts={} totalSize={}",
                sessionBucket, sessionKey, uploadId, sortedPartNumbers.size(), totalSize);
        boolean published;
        try {
            published = storageWorker.beginMultipartCommit(sessionBucket, sessionKey, uploadId, chunkKeys, totalSize);
        } catch (Exception e) {
            logger.error("completeMultipartUpload commit exception: bucket={} key={} uploadId={}", sessionBucket, sessionKey, uploadId, e);
            restoreSessionToActiveIfStillCompleting(uploadId, sessionBucket, sessionKey);
            return MultipartUploadResult.failure(MultipartUploadResult.Status.STORAGE_FAILURE,
                    "Exception publishing multipart manifest: " + e.getMessage());
        }

        if (!published) {
            logger.error("completeMultipartUpload commit failed (quorum not reached): bucket={} key={} uploadId={}", sessionBucket, sessionKey, uploadId);
            restoreSessionToActiveIfStillCompleting(uploadId, sessionBucket, sessionKey);
            return MultipartUploadResult.failure(MultipartUploadResult.Status.STORAGE_FAILURE,
                    "Failed to publish multipart manifest for upload " + uploadId);
        }
        logger.trace("completeMultipartUpload committed: bucket={} key={} uploadId={}", sessionBucket, sessionKey, uploadId);

        // Explicitly delete the active session keys since the Storage Nodes are 
        // now the source of truth for the completed multipart upload.
        cache.delete(MultipartUploadSession.sessionKey(uploadId));
        cache.setDelete(MultipartUploadSession.partsKey(uploadId));
        
        // Clean up part size metadata, but keep parts in storage for reconstruction on read
        for (int partNumber : sortedPartNumbers) {
            cache.delete(MultipartUploadSession.partSizeKey(uploadId, partNumber));
        }

        return MultipartUploadResult.success();
    }

    public MultipartUploadResult abortMultipartUpload(String bucket, String key, String uploadId) {
        String serialized = cache.get(MultipartUploadSession.sessionKey(uploadId));
        if (serialized == null) {
            return MultipartUploadResult.success(); // graceful no-op for unknown uploadId
        }

        MultipartUploadSession session = MultipartUploadSession.deserialize(serialized);

        MultipartUploadResult mismatch = rejectSessionTargetMismatch(session, bucket, key, uploadId);
        if (mismatch != null) {
            return mismatch;
        }

        String sessionBucket = session.bucket();
        String sessionKey = session.key();
        if (!cache.putIfPresent(
            MultipartUploadSession.sessionKey(uploadId),
            session.withStatus(MultipartUploadSession.UploadStatus.ABORTING).serialize())) {
            return MultipartUploadResult.success();
        }

        Set<String> partMembers = cache.setMembers(MultipartUploadSession.partsKey(uploadId));
        // Freeze parts set immediately after getting snapshot to prevent new reservations
        cache.setDelete(MultipartUploadSession.partsKey(uploadId));

        // TODO(architecture): The architecture doc specify that 
        // part deletion should be scheduled/asynchronous here. The client should receive 
        // an immediate ACK, and the query-processor (or a background GC process) should 
        // issue the delete commands to the Storage Nodes later. Currently we block synchronously.
        logger.trace("abortMultipartUpload: bucket={} key={} uploadId={} parts={}", sessionBucket, sessionKey, uploadId, partMembers.size());
        for (String partMember : partMembers) {
            int partNumber = Integer.parseInt(partMember);
            String partStorageKey = MultipartUploadSession.partStorageKey(sessionBucket, sessionKey, uploadId, partNumber);
            try {
                storageWorker.delete(UUID.randomUUID(), sessionBucket, partStorageKey);
            } catch (Exception e) {
                logger.warn("abortMultipartUpload part cleanup failed: uploadId={} partNumber={} storageKey={}", uploadId, partNumber, partStorageKey, e);
            }
            cache.delete(MultipartUploadSession.partSizeKey(uploadId, partNumber));
        }

        cache.delete(MultipartUploadSession.sessionKey(uploadId));

        return MultipartUploadResult.success();
    }

    // -------------------------------------------------------------------------
    // Private helpers
    // -------------------------------------------------------------------------

    private MultipartUploadSession findSession(String uploadId) {
        String serialized = cache.get(MultipartUploadSession.sessionKey(uploadId));
        if (serialized == null) {
            return null;
        }
        return MultipartUploadSession.deserialize(serialized);
    }

    private MultipartUploadResult rejectSessionTargetMismatch(
            MultipartUploadSession session,
            String requestBucket,
            String requestKey,
            String uploadId) {
        if (!session.bucket().equals(requestBucket) || !session.key().equals(requestKey)) {
            return MultipartUploadResult.failure(
                    MultipartUploadResult.Status.CONFLICT,
                    "Upload " + uploadId + " target mismatch");
        }
        return null;
    }

    private boolean transitionToCompleting(String uploadId) {
        MultipartUploadSession current = findSession(uploadId);
        if (current == null || current.status() != MultipartUploadSession.UploadStatus.ACTIVE) {
            return false;
        }
        return cache.putIfPresent(
                MultipartUploadSession.sessionKey(uploadId),
                current.withStatus(MultipartUploadSession.UploadStatus.COMPLETING).serialize());
    }

    private boolean isCompletingForTarget(String uploadId, String expectedBucket, String expectedKey) {
        MultipartUploadSession current = findSession(uploadId);
        if (current == null) {
            return false;
        }
        if (!current.bucket().equals(expectedBucket) || !current.key().equals(expectedKey)) {
            return false;
        }
        return current.status() == MultipartUploadSession.UploadStatus.COMPLETING;
    }

    private void restoreSessionToActiveIfStillCompleting(String uploadId, String expectedBucket, String expectedKey) {
        MultipartUploadSession current = findSession(uploadId);
        if (current == null) {
            return;
        }
        if (!current.bucket().equals(expectedBucket) || !current.key().equals(expectedKey)) {
            return;
        }
        if (current.status() != MultipartUploadSession.UploadStatus.COMPLETING) {
            return;
        }
        cache.putIfPresent(
                MultipartUploadSession.sessionKey(uploadId),
                current.withStatus(MultipartUploadSession.UploadStatus.ACTIVE).serialize());
    }

    private static List<Integer> sortedUniquePartNumbers(List<StorageService.CompletedPart> parts) {
        Set<Integer> seen = new HashSet<>();
        List<Integer> ordered = new ArrayList<>();
        for (StorageService.CompletedPart part : parts) {
            int number = part.partNumber();
            if (seen.add(number)) {
                ordered.add(number);
            }
        }
        Collections.sort(ordered);
        return ordered;
    }
}
