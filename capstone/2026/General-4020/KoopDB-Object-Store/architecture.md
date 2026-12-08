# System Architecture

## Overview

KoopDB is a distributed object storage system designed for fault tolerance and scalability. It splits data into erasure-coded shards and distributes them across a cluster of independent storage nodes. No single node holds the complete file, yet the file can be retrieved even if multiple nodes fail.

### Core Components

The architecture consists of four primary services:

1.  **Query Processors (Gateway):**
    - **Stateless Front-End:** Accepts S3 API requests from clients.
    - **Erasure Coding:** Encodes incoming data into `m` data + `k = n − m` parity shards and distributes them to storage nodes. Reconstructs data from any `m` available shards on retrieval. (Variable naming matches [`ErasureCoder`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/common-lib/src/main/java/com/github/koop/common/erasure/ErasureCoder.java): `m` = data shards, `k` = parity shards, `n = m + k` = total shards.)
    - **Routing:** Maps each `(bucket, key)` to a partition and to an erasure set using configuration loaded from Etcd (`erasure_set_configurations`, `partition_spread_configurations`).
    - **Multipart Manager:** Coordinates multipart upload sessions, tracking parts and publishing the final commit message.
    - **Discovery Cache (`NodeHealthTracker` + `NodeHealthProbe`):** Each QP maintains a local cache of storage-node liveness. A background probe issues `GET /health` to every known storage node every 5 s (2 s timeout) and drives a `HEALTHY → SUSPECT → DOWN` state machine. Data-path operations (`put`, `fetchShards`, `bucketExists`, `fetchListFromAnyNode`) consult the cache to **skip** DOWN nodes, eliminating the per-request connect-timeout penalty (today: a 10 s connect timeout on the data-path `HttpClient`) for known-dead peers. The cache is advisory only — quorum math is unchanged: DOWN nodes are skipped unconditionally, and if too few healthy nodes remain to meet quorum the operation fails fast rather than contacting written-off nodes. A DOWN-marked node is restored only by the background probe re-detecting it or by a later data-path request to it succeeding (opportunistic recovery).

2.  **Storage Nodes:**
    - **Stateful Backend:** Receives erasure-coded shards over HTTP and persists them to disk.
    - **Storage Engine:** Uses **RocksDB** (embedded key-value store) for the OpLog, object metadata (including each object's byte size, recorded on PUT so HEAD, GET, and ListObjectsV2 can report content length without re-reading shards and so multipart completion can validate part sizes), and bucket tables.
    - **Operation Log:** Maintains a per-partition, sequenced log of mutations (PUT, DELETE, bucket ops) used for repair.
    - **Repair Worker Pool:** Background workers (`RepairWorkerPool` in `StorageNodeServerV2`) detect missed sequence numbers when a node comes back online and replay them from peers to catch up.
    - **Garbage Collector:** A `GarbageCollectorWorker` per node walks the OpLog forward from a persistent `gc_cursor`, using a gossip-derived watermark to reap stale (superseded) versions in RocksDB transactions. A companion `BlobDeletionWorker` physically removes the blob bytes for keys the GC pass has marked obsolete.
    - **Multipart Chunk Storage:** Multipart parts are stored as ordinary shards under internal keys prefixed with `__mpu__:` on the same `/store/{partition}/{bucket}/<key>` path; on `CompleteMultipartUpload` the QP emits a `MultipartCommitMessage` whose payload lists the chunks rather than a single blob.

3.  **Kafka (Sequencer / Pub-Sub):**
    - Provides total ordering of mutating operations on a per-partition basis.
    - Query Processors publish ordered commit messages (`FileCommitMessage`, `MultipartCommitMessage`, `DeleteMessage`, `CreateBucketMessage`, `DeleteBucketMessage` — the full sealed list in [`Message`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/common-lib/src/main/java/com/github/koop/common/messages/Message.java)) to partition-keyed topics.
    - Storage nodes consume those messages and apply the corresponding atomic RocksDB writes.

4.  **Coordination Cluster (Metadata & State):**
    - **Etcd (3-node quorum):** Stores cluster topology, erasure-set configuration, and partition→erasure-set mapping. Acts as the source of truth for routing config; Query Processors and Storage Workers watch the relevant keys for changes.
    - **Redis:** Used by Query Processors to track multipart upload session state (active sessions, uploaded parts, cached part sizes). A `MemoryCacheClient` is available as an in-process substitute for dev/test.

5.  **Nginx Ingress (Kubernetes deployments only):**
    - Acts as the public-facing entry point in the k8s deployments, exposed as a `NodePort` on `30080`. Its `upstream` points at the Query Processor `ClusterIP` Service (`query-processor.koopdb.svc.cluster.local:8080`), letting kube-proxy load-balance across the 3 QP pods. Request buffering and `client_max_body_size` are disabled so large object PUTs stream straight through to the QPs. Configured via the inline ConfigMap inside [`k8s/07-nginx.yaml`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/k8s/07-nginx.yaml) (which additionally applies a `limit_req_zone ... 10r/s burst=20` rate limit on `location /`) and [`k8s-9/07-nginx.yaml`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/k8s/07-nginx.yaml) (no rate limit). Not present in the local `docker-compose.yml` topology, where clients hit Query Processors on ports `9001-9003` directly.

### Data Flow

#### 1. PUT Object

The system uses a two-stage write: shards are streamed first, and only after a write quorum acknowledges the shard upload is an ordered commit message published. This is **not** XA-style two-phase commit — there is no prepare/abort vote — but it does separate durable shard placement from the ordered metadata commit.

1.  **Client** sends a `PUT /{bucket}/{key}` request to any Query Processor.
2.  **QP** receives the data stream and erasure-encodes it into `n` total shards (`m` data + `k = n − m` parity). The defaults depend on deployment: the `docker-compose.yml` `etcd-seeder` block (used by the local dev stack **and** the system-tests cluster, since [`DockerComposeS3E2EIT`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/system-tests/src/test/java/koop/DockerComposeS3E2EIT.java) launches `../docker-compose.yml`) configures `n=6, m=4, k=2, write_quorum=5` (tolerates 2 node failures); the larger k8s deployments — [`docker-compose.k8s.yml`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/docker-compose.k8s.yml), [`docker-compose.k8s-local.yml`](https://github.com/S26-Distributed-Capstone/Koop/blob/main/docker-compose.k8s-local.yml), and [`k8s-9/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9) — use `n=9, m=6, k=3, write_quorum=7` (tolerates 3 node failures). Both configurations are read from `erasure_set_configurations` in Etcd at startup.
3.  **QP** looks up the partition's erasure set in Etcd and streams shards to the target storage nodes concurrently over HTTP (`PUT /store/{partition}/{bucket}/{key}`).
4.  **QP** waits for at least `write_quorum` shard upload ACKs from the storage nodes.
5.  **QP** publishes an ordered `FileCommitMessage` via Kafka to the partition's topic.
6.  **Storage Nodes** consume the sequenced commit message and atomically write OpLog + Metadata in RocksDB.
7.  **QP** waits for `write_quorum` commit ACKs and then responds `200 OK` to the client.

#### 2. GET Object

1.  **Client** sends a `GET /{bucket}/{key}` request.
2.  **QP** resolves the erasure set for the key and queries all `n` storage nodes for shard metadata.
3.  **QP** picks the **maximum reported version** across responding nodes. If that version's record is a tombstone the request returns `404 NoSuchKey`; if no shards respond at all the request also returns `404`.
4.  **QP** reconstructs the object via Reed-Solomon decoding from the shards at that max version. If fewer than `m` shards are available at the chosen version it falls back to an older version via `reconstructFromOlderVersion`; only an outright reconstruction failure surfaces as `500 InternalError`.
5.  **QP** streams the data back to the client.

#### 3. DELETE / Bucket Ops

DELETE, CreateBucket, and DeleteBucket follow the same Kafka-sequenced pattern as PUT: the QP publishes an ordered message, storage nodes consume it and apply an atomic RocksDB write (tombstone for deletes), and the client is acknowledged once a write quorum confirms the commit.

#### 4. Topology / Configuration Updates

- Topology and erasure-set changes are written to **Etcd**.
- Query Processors (and storage nodes where applicable) watch Etcd keys for changes and refresh their internal routing tables on update.

#### 5. Repair

When a storage node restarts and catches up on Kafka messages that it missed, it compacts messages using the latest version of each key to prevent redundant repairs, and then repairs any missing blobs in the background with a persistent RocksDb queue.

## Diagram Reference

For a visual representation of these components and their interactions, see the [C4 Container Diagram](https://github.com/S26-Distributed-Capstone/Koop/blob/main/docs/diagrams/workspace.dsl) and the rendered SVG diagrams in the `docs/diagrams/` folder.
