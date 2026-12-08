# Technologies & Dependencies

KoopDB leverages a modern Java stack focused on high-performance concurrency and distributed systems primitives.

## Core Language
- **Java 21 (LTS):** Utilizing the latest language features, particularly **Virtual Threads (Project Loom)** for handling massive concurrency in the Query Processors and Storage Nodes without reactive complexity.

## Key Libraries

### Web Framework
- **Javalin (7.0.1):** A lightweight, unopinionated web framework for Java/Kotlin.
  - Used for the REST API (S3 routes) on Query Processors.
  - Used for internal node-to-node communication APIs on Storage Nodes.
  - Configured to use Virtual Threads for optimal throughput.

### Storage Engine
- **RocksDB (8.10.0):** An embeddable persistent key-value store, used by Storage Nodes for **metadata only**. Column families: `op_log`, `metadata`, `buckets`, `uncommitted_writes`, `repair_queue`, `pending_deletes`, `gc_cursors` (see [`RocksDbStorageStrategy`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/storage-node/src/main/java/com/github/koop/storagenode/db/RocksDbStorageStrategy.java)). The RocksDB instance lives under `${STORAGE_DIR}/rocksdb`.
- **Filesystem (FileChannel):** The actual shard bytes are written as plain files on disk via `java.nio.channels.FileChannel`, under directories sibling to the RocksDB instance inside `${STORAGE_DIR}`.

### Erasure Coding
- **Backblaze JavaReedSolomon:** Reed-Solomon encoder/decoder used by [`ErasureCoder`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/common-lib/src/main/java/com/github/koop/common/erasure/ErasureCoder.java) on both the encode (PUT) and decode (GET) paths. Dependency `com.github.Backblaze:JavaReedSolomon` in [`common-lib/pom.xml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/common-lib/pom.xml).

### Serialization & Logging
- **Jackson (2.17.0):** JSON serialization/deserialization for API responses and internal messages.
- **Log4j 2 (2.23.1):** Asynchronous logging framework.

### Distributed Coordination
- **Etcd (via Jetcd 0.8.6):** Distributed key-value store holding cluster topology, erasure-set configuration, and partition→erasure-set mapping. Run as a 3-node quorum. The QP and Storage Nodes register Etcd watches so config changes propagate without a restart.
- **Redis (via Jedis 5.1.0):** In-memory store used by Query Processors to track multipart upload session state (active sessions, uploaded part numbers, cached part sizes). Not used for ordering.
- **Kafka (kafka-clients 3.7.0):** Per-partition sequencer and pub/sub bus for ordered commit messages (`FileCommitMessage`, `MultipartCommitMessage`, `DeleteMessage`, `CreateBucketMessage`, `DeleteBucketMessage`). Provides total ordering of mutations within a partition; "last write" is then determined by the sequence numbers persisted in each storage node's RocksDB metadata table. Reads pick the max version reported across storage nodes and reconstruct from ≥ `m` shards (falling back to an older version if not enough shards are present).

### Testing & Verification
- **JUnit 5 (5.10.2):** Unit and integration testing.
- **AWS SDK for Java v2 (`software.amazon.awssdk:s3`):** Used in system tests to drive the cluster through a real S3 client and verify S3-compatible behavior. The async client (`S3AsyncClient`) plus [`s3-transfer-manager 2.41.34`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/system-tests/pom.xml) exercise the high-level `uploadFile` / `downloadFile` flows, which internally chunk large objects into multipart uploads.
- **Testcontainers:** Used by [`DockerComposeS3E2EIT`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/system-tests/src/test/java/koop/DockerComposeS3E2EIT.java) (via `ComposeContainer`) to bring up the actual `docker-compose.yml` stack for true end-to-end tests.
- **In-process integration cluster:** Suites like [`RealStorageNodesIT`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/system-tests/src/test/java/koop/RealStorageNodesIT.java) spin up 9 `StorageNodeServerV2` instances inside a single JVM and substitute the external dependencies with in-memory fakes — `MemoryFetcher` for Etcd and `MemoryPubSub` for Kafka — so quorum, version, and repair logic can be exercised without Docker.

## Infrastructure
- **Docker & Docker Compose:** Containerization of all components for consistent development and deployment environments.
- **Maven:** Build automation and dependency management.
