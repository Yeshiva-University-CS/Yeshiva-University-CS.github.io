# Workflow Diagrams

This document displays the **planned target-state** workflow diagrams for each supported use case in the Koop distributed object store. Koop exposes an S3-compatible API; all operations flow through the **Query Processor (QP)** gateway before being fanned out to **Storage Nodes (SN)** via erasure-coded shards.

> **Related documents:**
> - [Scope](scope.md) — supported use cases and error cases
> - [Architecture Overview](architecture.md) — system component overview and redundancy model

> **Erasure configuration shown in the diagrams:** The sequence diagrams below depict the
> larger deployment configuration of `n = 9` total shards (`m = 6` data + `k = 3`
> parity, `write_quorum = 7`), which is what the [`k8s-9/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/) deployment and the
> [`docker-compose.k8s*.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose.k8s.yml) files seed. The default local
> [`docker-compose.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose.yml) (used by the system-tests E2E suite via
> [`DockerComposeS3E2EIT`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/system-tests/src/test/java/koop/DockerComposeS3E2EIT.java))
> and the smaller [`k8s/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/) deployment run `n = 6, m = 4, k = 2, write_quorum = 5`
> over 6 storage nodes; the flow is identical, only the numbers change. Where this document
> writes `≥ m` it means "at least the data-shard count" (reads need `m` shards to reconstruct);
> where it writes `≥ write_quorum` it means the shard upload / commit ACK threshold from
> `erasure_set_configurations` in Etcd. For the 9-node diagrams that is `m = 6` and
> `write_quorum = 7`.

---

## Table of Contents

1. [System Component Overview](#system-component-overview)
2. [PUT Object](#1-put-object)
3. [GET Object](#2-get-object)
4. [DELETE Object](#3-delete-object)
5. [Create Bucket](#4-create-bucket)
6. [Delete Bucket](#5-delete-bucket)
7. [Head Bucket (Bucket Exists)](#6-head-bucket-bucket-exists)
8. [List Objects in Bucket](#7-list-objects-in-bucket)
9. [Multipart Upload — Create](#8-multipart-upload--create)
10. [Multipart Upload — Upload Part](#9-multipart-upload--upload-part)
11. [Multipart Upload — Complete](#10-multipart-upload--complete)
12. [Multipart Upload — Abort](#11-multipart-upload--abort)
13. [Storage Node Repair Flow](#12-storage-node-repair-flow)
14. [Gossip-Based Garbage Collection](#13-gossip-based-garbage-collection)
15. [Node Discovery / Health Probing](#14-node-discovery--health-probing)

---

## System Component Overview

The following diagram shows the high-level components involved in every workflow. Each request enters through the S3-compatible HTTP gateway ([`Main.java`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/gateway/Main.java)), is processed by the [`StorageWorker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/StorageWorker.java), and is fanned out to the storage nodes in the target erasure set. Kafka (pub/sub) provides per-partition sequencing for write/delete and multipart commit ordering — commit messages are published to a partition-keyed topic so that all storage nodes in the erasure set apply mutations for a given partition in the same order. Redis (or an in-memory [`MemoryCacheClient`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/cache/MemoryCacheClient.java) in dev/test) is used by the Query Processor for multipart upload session tracking. Storage nodes persist shard bytes as files on disk and maintain operation metadata in RocksDB through [`StorageNodeServerV2`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/StorageNodeServerV2.java), [`StorageNodeV2`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/StorageNodeV2.java), and [`Database`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java).

![System Container Overview](https://github.com/S26-Distributed-Capstone/Koop/blob/main/docs/diagrams/Containers.svg)

---

## 1. PUT Object

**Route:** `PUT /{bucket}/{key}`

The QP erasure-encodes the object into `n` shards (9 in the configuration shown) and streams them concurrently to all storage nodes via HTTP. After `write_quorum` shard upload ACKs are received, the QP publishes an ordered PUT commit through Kafka. Storage nodes apply the sequenced commit by atomically writing OpLog + Metadata updates in RocksDB. The client is acknowledged only after `write_quorum` commit ACKs are received.

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Kafka as Kafka / PubSub (Sequencer)
    participant SN as Storage Nodes (×9)
    participant RDB as RocksDB (each SN)

    C->>QP: PUT /{bucket}/{key} [data]
    QP->>QP: Erasure-encode → 9 shards
    
    par Stream shards concurrently
        QP->>SN: PUT /store/{partition}/{key}?id=X [shard i]
    and
        SN-->>QP: 200 shard received
    end
    
    Note over QP: Wait for write_quorum (≥ 7)
    
    QP->>Kafka: Publish ordered PUT commit
    Kafka->>SN: Deliver sequenced PUT
    
    par Apply commit on nodes
        SN->>RDB: Atomic write OpLog + Metadata
    and
        RDB-->>SN: OK
    and
        SN-->>QP: 200 ACK
    end
    
    Note over QP: Wait for write_quorum (≥ 7)
    QP-->>C: 200 OK
```

### Error Cases

```mermaid
flowchart TD
    A[PUT request received] --> B{Content-Length > 0?}
    B -- No --> Z1[400 Bad Request]
    B -- Yes --> C[Erasure-encode + stream shards concurrently]
    C --> D{≥ write_quorum shard ACKs received?}
    D -- No --> Z2[500 Internal Error to client]
    D -- Yes --> K[200 OK to client]
```

---

## 2. GET Object

**Route:** `GET /{bucket}/{key}`

The QP queries all `n` storage nodes for their shard. At least `m` shards (the erasure-coding data-shard count) must be available to reconstruct the object. The QP streams the reconstructed data back to the client.

See [`StorageWorker.get()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/StorageWorker.java) and [`StorageNodeV2.retrieve()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/StorageNodeV2.java).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant SN as Storage Nodes (×n, here n=9)
    participant Disk as Disk (each SN)

    C->>QP: GET /{bucket}/{key}
    QP->>QP: Hash key → erasure set + partition
    par Request shards concurrently
        QP->>SN: GET /store/{partition}/{bucket}/{key}
        SN->>Disk: Read shard via "current" version pointer
        Disk-->>SN: shard bytes
        SN-->>QP: 200 + shard bytes
    end
    Note over QP: Collect available shards
    alt ≥ m shards available (here ≥6)
        QP->>QP: Erasure-decode → reconstruct object
        QP-->>C: 200 OK [object data stream]
    else < m shards available
        QP-->>C: 500 Internal Error (too many nodes lost)
    end
```

### Conflicting Versions

When nodes report different versions of the same key (e.g. a write is mid-commit), the QP picks the **maximum reported version** across responders and tries to reconstruct from the shards at that version. If fewer than `m` shards are present at the max version, it falls back to an older version via `reconstructFromOlderVersion` rather than failing. A latest-version tombstone short-circuits to `404 NoSuchKey`; only an outright reconstruction failure surfaces as `500 InternalError`.

```mermaid
flowchart TD
    A[Collect shard metadata responses] --> B{Any shards responded?}
    B -- No --> N[404 NoSuchKey]
    B -- Yes --> C[Pick maxVersion across responders]
    C --> T{Is maxVersion a tombstone?}
    T -- Yes --> N
    T -- No --> Q{≥ m shards at maxVersion?}
    Q -- Yes --> D[Reconstruct at maxVersion → return]
    Q -- No --> F[reconstructFromOlderVersion: try the next-lower version that has ≥ m shards]
    F --> R{Reconstruction succeeded?}
    R -- Yes --> D
    R -- No --> X[500 InternalError]
```

---

## 3. DELETE Object

**Route:** `DELETE /{bucket}/{key}`

DELETE is sequenced through Kafka to guarantee per-partition ordering with PUT. Storage nodes apply a tombstone commit in RocksDB (OpLog + Metadata) and acknowledge once durable. Physical shard cleanup is **decoupled** from the client ACK path: the commit handler enqueues the obsolete shard paths into the `pending_deletes` RocksDB column family, and the `BlobDeletionWorker` drains that queue asynchronously to remove shard files from disk. This keeps client latency bounded by the metadata commit and lets gossip-based garbage collection batch the actual disk work. See [§13 Gossip-Based Garbage Collection](#13-gossip-based-garbage-collection).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Kafka as Kafka / PubSub (Sequencer)
    participant SN as Storage Nodes (×n, n=9)
    participant RDB as RocksDB (each SN)

    C->>QP: DELETE /{bucket}/{key}
    QP->>Kafka: Publish ordered DELETE commit message
    Kafka->>SN: Deliver sequenced DELETE for this partition
    
    par Apply tombstone commit
        SN->>RDB: Atomic write tombstone in Metadata + OpLog
    and
        RDB-->>SN: OK
    and
        SN-->>QP: 200 ACK
    end
    
    Note over QP: Wait for write_quorum (≥ 7)
    QP-->>C: 204 No Content

    Note over SN: Asynchronous cleanup: Tombstone marks intent;
    Note over SN: BlobDeletionWorker drains pending_deletes
    Note over SN: column family.
```

---

## 4. Create Bucket

**Route:** `PUT /{bucket}`

Bucket creation is sequenced through Kafka/pub/sub. Storage nodes store the bucket record in their RocksDB bucket table (via [`Database.createBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java) and [`StorageNodeV2.createBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/StorageNodeV2.java)). A write quorum must acknowledge before the client is notified.

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Kafka as Kafka / PubSub (Sequencer)
    participant SN as Storage Nodes (×n, here n=9)
    participant RDB as RocksDB (each SN)

    C->>QP: PUT /{bucket}
    QP->>QP: Check if bucket already exists
    alt Bucket already exists
        QP-->>C: 409 Conflict (S3 BucketAlreadyExists)
    else Bucket does not exist
        QP->>Kafka: Publish CreateBucketMessage
        Kafka->>SN: Deliver ordered operation to all nodes
        SN->>RDB: Atomic write → Bucket table + OpLog entry
        SN-->>QP: ACK
        Note over QP: Wait for write_quorum commit ACKs (here ≥7)
        QP-->>C: 200 OK
    end
```

---

## 5. Delete Bucket

**Route:** `DELETE /{bucket}`

Bucket deletion publishes a `DeleteBucketMessage` via pub/sub. Storage nodes write a tombstone to the RocksDB bucket table (via [`Database.deleteBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java)). The bucket record is logically deleted; any remaining objects in the bucket are not immediately purged.

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Kafka as Kafka / PubSub (Sequencer)
    participant SN as Storage Nodes (×n, here n=9)
    participant RDB as RocksDB (each SN)

    C->>QP: DELETE /{bucket}
    QP->>Kafka: Publish DeleteBucketMessage
    Kafka->>SN: Deliver ordered operation to all nodes
    SN->>RDB: Write tombstone → Bucket table + OpLog entry
    SN-->>QP: ACK
    QP-->>C: 204 No Content
```

---

## 6. Head Bucket (Bucket Exists)

**Route:** `HEAD /{bucket}`

A lightweight existence check. The QP queries the bucket table on storage nodes and returns 200 if the bucket exists, 404 if not.

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant SN as Storage Nodes (×n, here n=9)
    participant RDB as RocksDB (each SN)

    C->>QP: HEAD /{bucket}
    QP->>SN: Check bucket in bucket table
    SN->>RDB: Lookup bucket key
    RDB-->>SN: Found / Not Found
    SN-->>QP: Result
    alt Bucket exists
        QP-->>C: 200 OK
    else Bucket not found
        QP-->>C: 404 Not Found
    end
```

---

## 7. List Objects in Bucket

**Route:** `GET /{bucket}?prefix=...&max-keys=...`

The QP fans out per partition, but for each partition it queries one healthy storage node at a time and uses the **first successful response** ([`StorageWorker.fetchListFromAnyNode`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/StorageWorker.java)). No per-item quorum check is performed; because every mutation is Kafka-sequenced and each storage node converges on the same per-partition log, a caught-up node gives the same answer. The eventual-consistency window during a divergence is therefore bounded by Kafka consumer lag rather than reconciled per-item across replicas. Objects in the same bucket may be spread across different erasure sets (based on partitioning), so every owning partition is contacted.

See [`Database.listItemsInBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java) and [`StorageNodeV2.listItemsInBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/StorageNodeV2.java).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant SN as Storage Nodes (×n, here n=9)
    participant RDB as RocksDB (each SN)

    C->>QP: GET /{bucket}?prefix=animals/
    loop For each partition owning the bucket
        QP->>SN: Try the next healthy node (skip DOWN nodes)
        SN->>RDB: Range scan metadata table (sorted by key)
        RDB-->>SN: Metadata entries
        SN-->>QP: ObjectSummary records (or error → try next node)
    end
    QP->>QP: Merge per-partition results
    QP-->>C: 200 OK [XML ListBucketResult]
```

---

## 8. Multipart Upload — Create

**Route:** `POST /{bucket}/{key}?uploads`

Initiates a multipart upload session. The QP generates a unique `uploadId` and stores the session state in the cache (Redis in production, in-memory for dev/test). No data is written to storage nodes at this stage.

See [`MultipartUploadManager.initiateMultipartUpload()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/MultipartUploadManager.java).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Cache as Cache (Redis / MemoryCache)

    C->>QP: POST /{bucket}/{key}?uploads
    QP->>QP: Generate uploadId = UUID
    QP->>Cache: Store session → mpu:session:{uploadId} (status=ACTIVE)
    QP-->>C: 200 OK [XML InitiateMultipartUploadResult with uploadId]
```

---

## 9. Multipart Upload — Upload Part

**Route:** `PUT /{bucket}/{key}?partNumber=N&uploadId=X`

Each part is stored as an independent erasure-coded object on the storage nodes using a derived key. The cache is updated only **after** the storage nodes confirm the shard write, ensuring the client is not ACKed until the part is durably stored. The part's byte size is also cached for use during completion.

See [`MultipartUploadManager.uploadPart()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/MultipartUploadManager.java).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Cache as Cache (Redis)
    participant SW as Storage Worker
    participant SN as Storage Nodes

    C->>QP: PUT /{bucket}/{key}?partNumber=N&uploadId=X
    
    QP->>Cache: Check mpu:session:{uploadId} is ACTIVE
    alt Session missing/aborted
        QP-->>C: 404/409 Error
    end

    Note over QP,Cache: 1. Atomically reserve part number
    QP->>Cache: setAddIfAbsent(mpu:parts:{uploadId}, partNumber)
    
    alt Part already reserved
        QP-->>C: 409 Conflict
    else Reservation Success
    
        QP->>SW: put(partStorageKey, length, data)
        
        Note over SW,SN: SW handles erasure-coding, concurrent<br/>streaming, and distributed commit.
        SW->>SN: Stream erasure-coded shards
        SN-->>SW: Quorum ACKs received
        
        alt Storage Failure
            SW-->>QP: False / Exception
            QP->>Cache: setRemove(mpu:parts:{uploadId}, partNumber)
            QP-->>C: 500/503 Storage Failure
        else Storage Success
            SW-->>QP: True
            
            Note over QP,Cache: 2. Verify session wasn't aborted during I/O
            QP->>Cache: Check session still ACTIVE
            
            alt Session aborted during upload
                QP->>SW: delete(partStorageKey)
                SW->>SN: Delete orphaned shards
                QP->>Cache: setRemove(mpu:parts:{uploadId}, partNumber)
                QP-->>C: 409 Conflict
            else Session Still Active
                Note over QP,Cache: 3. Finalize part metadata
                QP->>Cache: Store part size (mpu:partsize:{uploadId}:{N})
                QP-->>C: 200 OK
            end
        end
    end
```

---

## 10. Multipart Upload — Complete

**Route:** `POST /{bucket}/{key}?uploadId=X`

The QP verifies all declared parts are present in the cache and that cached sizes are valid, then transitions the session to `COMPLETING` and publishes a [`MultipartCommitMessage`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/common-lib/src/main/java/com/github/koop/common/messages/Message.java) via pub/sub to the partition-keyed topic. The message carries the ordered list of part numbers. **Parts are not concatenated or re-uploaded** — they remain as individual erasure-coded shards in storage; reconstruction happens on read. The cache session and part metadata are cleaned up after successful publish.

See [`MultipartUploadManager.completeMultipartUpload()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/MultipartUploadManager.java).

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Cache as Cache (Redis / MemoryCache)
    participant SW as StorageWorker
    participant Kafka as Kafka / PubSub

    C->>QP: POST /{bucket}/{key}?uploadId=X [XML part list]
    QP->>Cache: Verify session exists + status=ACTIVE
    QP->>Cache: Verify all declared part numbers in mpu:parts:{uploadId}
    alt Missing parts
        QP-->>C: 409 Conflict (missing parts)
    end
    QP->>Cache: Verify cached size exists for each part
    alt Missing part size
        QP-->>C: 409 Conflict (missing cached size)
    end
    QP->>Cache: Mark session status=COMPLETING
    QP->>SW: sendMessage(bucket, key, MultipartCommitMessage{partNumbers})
    SW->>Kafka: Publish MultipartCommitMessage to partition-keyed topic
    alt Publish failed
        QP->>Cache: Restore session status=ACTIVE
        QP-->>C: 500 Internal Error
    end
    Kafka-->>SW: ACK
    QP->>Cache: Delete mpu:session:{uploadId} + mpu:parts:{uploadId}
    QP->>Cache: Delete part size entries for each part
    QP-->>C: 200 OK [XML CompleteMultipartUploadResult]

    Note over Kafka: Storage nodes consume MultipartCommitMessage\nand record multipart metadata in RocksDB (StorageNodeV2)
```

---

## 11. Multipart Upload — Abort

**Route:** `DELETE /{bucket}/{key}?uploadId=X`

The session is marked as `ABORTING`. The client is ACKed immediately (`204 No Content`), and part-shard deletion continues asynchronously in the background (best-effort per part). Cache state is cleaned up once abort processing finishes.

```mermaid
sequenceDiagram
    participant C as S3 Client
    participant QP as Query Processor
    participant Cache as Cache (Redis / MemoryCache)
    participant SW as StorageWorker
    participant SN as Storage Nodes (×n, here n=9)

    C->>QP: DELETE /{bucket}/{key}?uploadId=X
    QP->>Cache: Check mpu:session:{uploadId} exists
    alt Session not found
        QP-->>C: 204 No Content (graceful no-op)
    end
    QP->>Cache: Mark mpu:session:{uploadId} status=ABORTING
    QP-->>C: 204 No Content
    QP->>Cache: Read mpu:parts:{uploadId}
    loop For each uploaded part (asynchronous, best-effort)
        QP->>SW: delete(requestId, bucket, partStorageKey)
        SW->>SN: DELETE /store/{partition}/{bucket}/{key}
        SN-->>SW: ACK (errors ignored, cleanup continues)
        QP->>Cache: Delete part size entry for this part
    end
    QP->>Cache: Remove mpu:session:{uploadId} + mpu:parts:{uploadId}
    Note over QP: Background cleanup job completes independently
```

---

## 12. Storage Node Repair Flow

When a storage node comes back online after missing operations, it detects the gap by comparing the sequence number it last processed against the sequence number of the next incoming operation. It enters repair mode, broadcasts to peer nodes for the missed operations, and replays them — skipping any keys that have already been updated since the node came back online.

```mermaid
flowchart TD
    A[Storage Node receives operation with seq N] --> B{N == last_seq + 1?}
    B -- Yes --> C[Process operation normally]
    B -- No --> D[Enter Repair Mode]
    D --> E[Continue processing new operations\nTrack keys modified since coming back online]
    D --> F[Broadcast to peer nodes:\nRequest ops from last_seq+1 to N-1]
    F --> G[Peer nodes respond with missed operations]
    G --> H{For each missed operation:\nDoes key conflict with post-recovery ops?}
    H -- Yes --> I[Skip repair op for this key\nPost-recovery version takes precedence]
    H -- No --> J[Apply missed operation to RocksDB\nOpLog + Metadata]
    J --> K[Increment last known sequence number]
    I --> K
    K --> L{All missed ops replayed?}
    L -- No --> H
    L -- Yes --> M[Exit Repair Mode]
```

---

## 13. Gossip-Based Garbage Collection

Storage nodes periodically gossip their current sequence number (and the lowest sequence number of any active GET in flight). Any shard data associated with a sequence number below the global minimum is safe to physically delete from disk.

```mermaid
sequenceDiagram
    participant SN1 as Storage Node 1
    participant SN2 as Storage Node 2
    participant SN3 as Storage Node 3…9
    participant Disk as Disk (each SN)

    loop Periodic gossip interval
        SN1->>SN2: Gossip min(my_seq, lowest_active_GET_seq)
        SN1->>SN3: Gossip min(my_seq, lowest_active_GET_seq)
        SN2->>SN1: Gossip min(my_seq, lowest_active_GET_seq)
        SN2->>SN3: Gossip min(my_seq, lowest_active_GET_seq)
    end

    Note over SN1,SN3: Each node computes global_min = min of all received values

    SN1->>Disk: Physically delete shards with seq < global_min
    SN2->>Disk: Physically delete shards with seq < global_min
    SN3->>Disk: Physically delete shards with seq < global_min
    Note over SN1,Disk: Shards at seq ≥ global_min are retained\n(may be needed by in-flight GETs)
```

---

## 14. Node Discovery / Health Probing

Each Query Processor maintains a local [`NodeHealthTracker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/NodeHealthTracker.java) that classifies every known storage node as `HEALTHY`, `SUSPECT`, or `DOWN`. A background [`NodeHealthProbe`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/NodeHealthProbe.java) refreshes the cache every 5 s by issuing `GET /health` to every machine in the current `ErasureSetConfiguration`. Data-path operations (`put`, `fetchShards`, `bucketExists`, `fetchListFromAnyNode` in [`StorageWorker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/StorageWorker.java)) consult the tracker to skip nodes known to be down — avoiding the full per-request HTTP timeout (today: a 10 s connect timeout on the data-path `HttpClient`) for each dead peer — while keeping the quorum denominator unchanged.

Exclusion semantics: DOWN nodes are skipped unconditionally, but the tracker is advisory only — it never reduces quorum requirements. If too few healthy nodes remain to make progress (e.g. fewer than `m` for reads or fewer than `writeQuorum` for writes), the operation fails fast rather than contacting nodes the tracker has written off. A DOWN-marked node returns to service only when the background probe re-detects it, or when a later data-path request to it succeeds — any successful response immediately promotes it back to HEALTHY (opportunistic recovery).

```mermaid
flowchart LR
    subgraph QP[Query Processor]
        Probe[NodeHealthProbe<br/>scheduled tick · 5s]
        Tracker[(NodeHealthTracker<br/>HEALTHY → SUSPECT → DOWN)]
        Worker[StorageWorker<br/>put / get / bucketExists / list]
        Probe -- recordSuccess /<br/>recordFailure --> Tracker
        Worker -- getHealthyNodes /<br/>isHealthy --> Tracker
        Worker -- recordSuccess /<br/>recordFailure on data-path<br/>outcomes --> Tracker
    end

    SN1[Storage Node 1<br/>GET /health → 200]
    SN2[Storage Node 2<br/>connection refused]
    SN3[Storage Node 3…N]

    Probe -- HTTP GET /health<br/>2s timeout --> SN1
    Probe -- HTTP GET /health<br/>2s timeout --> SN2
    Probe -- HTTP GET /health<br/>2s timeout --> SN3

    Worker -- shard / bucket /<br/>list HTTP calls<br/>(healthy nodes only) --> SN1
    Worker -- skipped while DOWN<br/>(no fallback —<br/>fail fast if quorum lost) --> SN2
    Worker --> SN3
```

State transitions:

| From → To | Trigger |
|---|---|
| `HEALTHY` → `SUSPECT` | 1 consecutive probe or data-path failure |
| `SUSPECT` → `DOWN` | 1 additional failure (default threshold = 2) |
| `SUSPECT` / `DOWN` → `HEALTHY` | Any successful probe or data-path response |

The QP `/health` endpoint surfaces the live counts (`API Gateway is healthy! / Storage Nodes: H healthy, S suspect, D down`) for monitoring.

---

## RocksDB Table Reference

The [`Database`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java) facade is backed by [`RocksDbStorageStrategy`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/RocksDbStorageStrategy.java), which declares **seven** RocksDB column families. The first three are written atomically on every PUT/DELETE/bucket operation; the remaining four support repair, GC, and asynchronous blob deletion.

| Column family | Key | Value | Purpose |
|---|---|---|---|
| **`op_log`** | Sequence Number | `(key, operation)` | Ordered per-partition log of all mutations; enables repair |
| **`metadata`** | Object Key | `(partition, seq, location)` | Latest shard location per object key; supports regular, multipart, and tombstone versions |
| **`buckets`** | Bucket Name | `(partition, seq, deleted)` | Bucket existence and tombstone tracking |
| **`uncommitted_writes`** | Request ID | Per-shard staging entry | Tracks shards that have arrived from the QP but whose Kafka commit has not yet been observed |
| **`repair_queue`** | Sequence Number | Pending repair task | Persistent queue consumed by [`RepairWorkerPool`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/RepairWorkerPool.java) to catch up after a node restart |
| **`pending_deletes`** | Blob Key | Tombstone marker | Obsolete shard paths enqueued on DELETE / GC; drained asynchronously by [`BlobDeletionWorker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/gc/BlobDeletionWorker.java) |
| **`gc_cursors`** | Partition | Last-scanned seqNum | Persistent cursor used by [`GarbageCollectorWorker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/gc/GarbageCollectorWorker.java) so each GC pass examines only new oplog entries |

The actual shard bytes are **not** stored in RocksDB — they are written as files on the filesystem under `${STORAGE_DIR}` via `java.nio.channels.FileChannel`. The RocksDB instance itself lives at `${STORAGE_DIR}/rocksdb`.

See [`Database.putItem()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java), [`Database.deleteItem()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java), and [`Database.createBucket()`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/Database.java) for the atomic write implementations.
