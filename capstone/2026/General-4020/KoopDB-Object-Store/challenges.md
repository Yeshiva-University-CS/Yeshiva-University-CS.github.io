# Distributed System Rationale

## Scalability

Storing all data on a single node is problematic; utilizing additional machines provides more storage capacity.

Fixed partitions, or virtual nodes, allow data to be split across nodes when adding capacity, avoiding the need to repartition everything when adding nodes.

## Durability

Relying on a single node risks complete data loss if that node experiences a failure.

The system addresses this durability concern through erasure coding.

Kafka ensures durable message delivery to storage nodes

Storage nodes store metadata in persistent RocksDB databases which is durable to failures

## Throughput

Separating writers and readers from the storage nodes allows the system to scale its IO capabilities.

Utilizing multiple nodes significantly increases overall throughput.

This throughput increase aligns with the benefits of system scalability.

# Distributed System Challenges & Solutions

## Fault Tolerance

- **Challenge:** Distributing data across nodes means the system must handle individual node failures.
- **Solution:** Erasure coding + asynchronous repair allows the system to tolerate a specified number (`k`) of node failures.
- **Benefit:** Erasure coding saves space compared to standard redundant data replication.
- Control plane (etcd, redis, kafka) run as clusters which are fault tolerant

## Recovery & Retries

- When a node returns online, it initiates a repair procedure utilizing durable message delivery via Kafka.
- If an internal write or delete operation fails, the system retries the operation internally.
- If the gateway goes down, the client handles the retry from the S3 side.

### Asynchronous Repair Concurrency & Resilience
- **Challenge:** Node repairs must survive node restarts, avoid duplicating effort for the same object, and avoid interfering with ongoing live client writes.
- **Solution:** Repairs are enqueued into a persistent `RocksDbRepairQueue`. This queue automatically deduplicates overlapping repair requests for the same blob, keeping only the highest sequence offset. A pool of virtual threads (`RepairWorkerPool`) polls this queue but explicitly defers any repairs for keys that are actively being written to (checked via a `WriteTracker`). 
- **Benefit:** If a storage node crashes, no distinct recovery phase is needed—the poller simply resumes processing the persistent queue on startup. Concurrent writes are protected from being overwritten by stale background repairs.

### Offline Nodes

- The system is fault-tolerant and continues to operate even if nodes are missing.
- Returning nodes can retrieve missed operations from Kafka or other nodes.

### Discovery Cache for Dead Storage Nodes

- **Challenge:** Without health awareness, every QP request paid the full per-request HTTP timeout (today: a 10 s connect timeout on the data-path `HttpClient`) for each unreachable storage node. One dead node added the full connect-timeout cost to every GET/PUT; three dead nodes (still within fault tolerance) compounded that delay, inflating sub-second requests into multi-second ones.
- **Sub-challenge — stale health cache:** A cached "DOWN" marking can become wrong: the node may have recovered, or a transient network blip may have falsely marked a healthy node as down. A naive hard-exclusion cache would prevent recovery indefinitely (false negative) or shed load unnecessarily (false positive).
- **Solution:** Each QP runs a [`NodeHealthTracker`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/NodeHealthTracker.java) (state machine: `HEALTHY → SUSPECT → DOWN`) fed by both a periodic [`NodeHealthProbe`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/NodeHealthProbe.java) (5 s interval, `GET /health`) and outcomes of real data-path requests. Data-path operations **skip** DOWN nodes — the exclusion is unconditional, but the cache is advisory only: it never reduces quorum requirements. If too few healthy nodes remain to meet quorum, the operation fails fast rather than contacting nodes the tracker has written off. A DOWN-marked node returns to service only when the background probe re-detects it, or when a later data-path request to it succeeds — any successful response immediately promotes it back to `HEALTHY` (opportunistic recovery).
- **Benefit:** Dead-node latency drops to sub-second on the fast path, the quorum denominator is never reduced, and the cache self-heals against both false positives (probe re-detects recovery) and false negatives (data-path successes override stale DOWN markings).

## Write Consistency

- **Challenge:** Ensuring shards are successfully written to a write quorum of nodes.
- **Solution:** The system uses a **two-stage write** (not XA-style two-phase commit — there is no prepare/abort vote). Shards are first streamed to the storage nodes; once a write quorum of shard ACKs is received, a single ordered commit message is dispatched via Kafka and storage nodes apply the corresponding RocksDB write when they consume it.

## PUT/DELETE Ordering

- **Challenge:** Concurrent writes, such as two PUTs to the same key, can lead to inconsistent states if storage nodes apply them in different orders.
- **Solution:** Kafka sequencing (same topic and partition) assigns a sequence number for each operation within a data partition.
- **Benefit:** Regardless of arrival time, nodes know how requests compare to one another, allowing the system to logically resolve the latest commit.

## Read Consistency & Version Conflicts

- **Challenge:** Different nodes may return conflicting versions of data during a read.
- **Solution:** The QP selects the **maximum readable version** reported across responding storage nodes and reconstructs from the shards at that version.

### Handling Stale Data

- If the chosen max version has fewer than `m` shards available (so Reed-Solomon cannot reconstruct from it), the QP falls back to an older version via `reconstructFromOlderVersion` instead of failing.
- A latest-version tombstone short-circuits to `404 NoSuchKey`; an outright reconstruction failure surfaces as `500 InternalError`.

## Garbage Collection & Watermarks

- Storage nodes gossip about their per-partition cursors and active reads; the resulting **gossip-derived watermark** (not a formal consensus protocol) tells each node which versions are safe to physically reap.

### Clock Drift & Stale Peers in Gossip
- **Challenge:** Wall-clock drift between nodes makes absolute timestamps unreliable for staleness checks. Furthermore, if a node goes offline, its last gossiped state could permanently stall the global watermark.
- **Solution:** The system uses **receiver-side clock timestamping**. When a node receives a gossip message, it records the update against its *own* clock, ignoring the sender's absolute timestamp. If a peer hasn't been heard from within a strict staleness window, it is excluded from the global minimum calculation. 

### Hung Reads (Watermark Pinning)
- **Challenge:** If a client disconnects unexpectedly or a server-side bug bypasses a close procedure during a GET request, the active read handle might never close. This permanently pins the partition's minimum active sequence number, blocking the garbage collector from reclaiming old versions.
- **Solution:** The `ActiveReadTracker` enforces **TTL leases** for active reads. A background pruner sweeps the tracker and forcibly evicts any read handle older than a configured maximum lease duration, decrementing the reference count and allowing the GC watermark to safely advance.

## Data Version Overload

- **Challenge:** Versioning can result in stale object versions consuming too much space over time.
- **Solution:** Nodes gossip to determine the lowest version level still actively in use.
- **Cleanup:** Any node possessing a version lower than the active baseline deletes that data.

## Physical Disk Consistency (Crash Resilience)

- **Challenge:** Deleting a physical blob from the filesystem and removing its metadata from the database are separate operations. If a storage node crashes exactly between committing the metadata deletion and unlinking the physical file, the untracked file will permanently consume disk space (a storage leak).
- **Solution:** The system decouples physical deletion from metadata cleanup. Deletions are logged to a durable `pending_deletes` queue in RocksDB in the exact same transaction as the metadata removal. A background `BlobDeletionWorker` asynchronously drains this queue and issues the `Files.deleteIfExists` calls. 
- **Benefit:** If the node crashes, the pending-deletion entry survives in RocksDB and is re-processed on startup, guaranteeing that no untracked blobs accumulate on disk.

## Multi-Stage Operation Consistency (Multipart Uploads)

- **Challenge:** Multi-part uploads introduce severe concurrency and synchronization risks (e.g., race conditions between concurrent part uploads, completion calls, and aborts) and pose a massive I/O penalty if large files must be physically assembled upon completion.
- **Solution (Concurrency Control):** The system enforces strict state machine transitions (`ACTIVE` → `COMPLETING` / `ABORTING`) using a Redis cache. Part uploads require an **atomic reservation** (`setAddIfAbsent`) in the cache's part set before any data is streamed to storage nodes. If an upload is concurrently aborted or completing, the reservation fails instantly, and any orphaned shards are rolled back. 
- **Solution (Read-Time Reconstruction):** To eliminate the I/O bottleneck of assembling files on write, the `completeMultipartUpload` process never materializes the full object. Instead, it dispatches a **manifest** (via the two-phase `CommitCoordinator` and Kafka) listing the individual part keys. The erasure-coded shards remain distributed; the system dynamically fetches, reconstructs, and concatenates the parts on the fly during a client GET request.
- **Solution (Namespace Isolation):** To prevent multipart chunk keys from colliding with user-defined keys on the storage nodes, individual part shards are written utilizing a protected, non-user-controllable namespace format (`__mpu__:{bucket}:{key}:{uploadId}:{partNumber}`).

## Bucket Item Consistency

- **Challenge:** Storage nodes commit in order, but not always simultaneously, so the per-node view of a bucket can diverge briefly.
- **Solution:** Bucket listings are served per-partition from a single healthy storage node — [`fetchListFromAnyNode`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/query-processor/src/main/java/com/github/koop/queryprocessor/processor/StorageWorker.java) walks the healthy node list and returns the first successful response. Because every mutation is Kafka-sequenced and each storage node converges on the same per-partition log, any node that has caught up gives the same answer; the eventual-consistency window during a divergence is bounded by Kafka consumer lag rather than reconciled per-item across replicas.
