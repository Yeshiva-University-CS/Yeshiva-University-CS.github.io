# Installation and Setup

KoopDB ships two deployment flavors:

- **Docker Compose** — single-host local stack (default for development and the `system-tests` suite).
- **Kubernetes (k3s)** — multi-node cluster deployment, available in two sizings under [`k8s/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/) and [`k8s-9/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/).

Both orchestrate the same services (Query Processors, Storage Nodes, Etcd, Kafka, Redis), so the env-var and erasure-config sections below apply to either.

## Prerequisites

- **Java 21 JDK** (for building the JARs)
- **Maven 3.8+**
- **Docker** and **Docker Compose**
- **AWS CLI** (optional, for interacting with the running cluster)

## Building the Project

1.  Clone the repository:
    ```bash
    git clone https://github.com/S26-Distributed-Capstone/Koop.git
    cd Koop
    ```

2.  Compile and package the project using Maven:
    ```bash
    mvn clean package -DskipTests
    ```
    This will generate the necessary JAR files in `query-processor/target/` and `storage-node/target/`.

## Running the Cluster

1.  Start the cluster using Docker Compose:
    ```bash
    docker-compose up --build
    ```
    This command will build the Docker images for the query processor and storage node services and launch:
    - **6 Storage Nodes** (replicas) on ports `8001-8006` internally mapped to `8080`.
    - **3 Query Processors** (replicas) on ports `9001-9003` internally mapped to `8080`.
    - **Etcd Cluster** (3 nodes, `etcd1`, `etcd2`, `etcd3`) for metadata management.
    - **Kafka** (single broker, KRaft mode, port `9092`) for per-partition commit-message ordering.
    - **Redis** instance for multipart upload session state.
    - **etcd-seeder** (one-shot) which writes the initial `erasure_set_configurations` and `partition_spread_configurations` keys into Etcd.

2.  Verify the services are running:
    ```bash
    docker-compose ps
    ```
    You should see `storage-node-1..6`, `query-processor-1..3`, `etcd1/etcd2/etcd3`, `kafka`, and `redis-master` in the `Up` state (plus a short-lived `etcd-seeder` that exits after seeding).

## Service Environment Variables

If you run services outside Docker Compose, you must supply these environment variables. The lists below match what the code actually reads (`System.getenv` callsites) and what the in-tree compose / k8s manifests set.

### Storage Node
| Variable | Description |
| --- | --- |
| `APP_PORT` | HTTP listen port (default `8080`) |
| `STORAGE_DIR` | On-disk persistence directory (the k8s manifests mount `/storage`) |
| `ETCD_URL` | Etcd endpoint (e.g. `http://etcd1:2379`) |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka bootstrap servers (e.g. `kafka:9092`) |
| `NODE_IP` | This node's identity / advertised hostname |
| `LOG_LEVEL` | log4j level (optional; both manifests set `DEBUG`) |

### Query Processor
| Variable | Description |
| --- | --- |
| `ETCD_URL` | Etcd endpoint |
| `REDIS_URL` | Redis URL for multipart session state (default `redis://localhost:6379`) |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka bootstrap servers |
| `NODE_IP` | This QP's identity for logging/metrics |
| `LOG_LEVEL` | log4j level (optional; both manifests set `DEBUG`) |

> The QP HTTP port is hardcoded to `8080`; `APP_PORT` and `STORAGE_NODE_URL` are still set in some compose files but no longer read by the QP and should be considered vestigial.

## Erasure Configuration

The erasure-set parameters are seeded into Etcd at startup. Two sizings ship in-tree:

| Deployment | Erasure config | Tolerance |
| --- | --- | --- |
| [`docker-compose.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose.yml) (local dev + system-tests) | n=6, m=4, write_quorum=5 (1 erasure set, 6 storage-node containers) | 2 node failures |
| [`docker-compose-local.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose-local.yml) | n=6, m=4, write_quorum=5 | 2 node failures |
| [`k8s/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/) (small k3s deployment) | n=6, m=4, write_quorum=5 (2 erasure sets × 6 pods) | 2 node failures |
| [`docker-compose.k8s.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose.k8s.yml) / [`docker-compose.k8s-local.yml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/docker-compose.k8s-local.yml) | n=9, m=6, write_quorum=7 | 3 node failures |
| [`k8s-9/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/) (large k3s deployment) | n=9, m=6, write_quorum=7 (2 erasure sets × 9 pods) | 3 node failures |

The flow is identical across all of them; only the seeded numbers and the number of storage-node replicas differ. The seeded etcd keys are:

- `erasure_set_configurations` — list of erasure sets, each with `n` (total shards), `m` (data shards), `write_quorum`, and the list of `(ip, port)` machines. The parity-shard count is computed as `k = n − m`.
- `partition_spread_configurations` — mapping of partitions to erasure sets.

**How to change the topology:**

- *Docker Compose:* edit the `etcd-seeder` `command` block in the relevant `docker-compose*.yml` and restart the cluster.
- *Kubernetes:* edit the JSON files under [`k8s/etcd-data/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/etcd-data/) (or [`k8s-9/etcd-data/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/etcd-data/)). [`deploy.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/deploy.sh) mounts them as the `etcd-seeder-config` ConfigMap consumed by [`05-etcd-seeder.yaml`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/05-etcd-seeder.yaml).

## Stopping the Cluster

To stop the cluster and remove containers/networks:
```bash
docker-compose down
```

To remove volumes (persisted data) as well:
```bash
docker-compose down -v
```

## Kubernetes Deployment

The [`k8s/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s/) (6-node erasure sets) and [`k8s-9/`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/) (9-node erasure sets) directories contain a self-contained k3s deployment: manifests + helper scripts. Both target a remote control-plane node configured in [`config.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/config.sh) (`SERVER`, `DOCKERHUB_USER`, `SSH_PASS`) and apply everything into a `koopdb` namespace.

### Manifest layout

| File | Purpose |
| --- | --- |
| `00-namespace.yaml` | Creates the `koopdb` namespace |
| `01-etcd.yaml` | 3-replica etcd StatefulSet (`etcd-headless` + `etcd` services) |
| `02-kafka.yaml` | Kafka broker (KRaft mode) |
| `03-redis.yaml` | Redis StatefulSet (multipart session state) |
| `04-storage-nodes.yaml` | Two `storage-node-setN` StatefulSets with pod anti-affinity per erasure set |
| `05-etcd-seeder.yaml` | One-shot Job that writes `erasure_set_configurations` + `partition_spread_configurations` from the `etcd-seeder-config` ConfigMap |
| `06-query-processor.yaml` | 3-replica QP Deployment + `ClusterIP` Service |
| `07-nginx.yaml` | 2-replica nginx fronting the QP service, exposed as `NodePort` on `30080` |

Nodes are pinned with the `koopdb/role` label: `cp` for control-plane (etcd, seeder) and `worker` for data-plane (storage nodes, QPs, nginx, kafka, redis). [`label-nodes.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/label-nodes.sh) holds the IP-to-role mapping for the target cluster.

### Scripts

| Script | What it does |
| --- | --- |
| [`build.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/build.sh) | Builds `${DOCKERHUB_USER}/query-processor:latest` and `${DOCKERHUB_USER}/storage-node:latest` and pushes both to Docker Hub |
| [`label-nodes.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/label-nodes.sh) | Labels k3s nodes `koopdb/role=cp|worker` |
| [`deploy.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/deploy.sh) | SCPs the manifests, generates the `etcd-seeder-config` ConfigMap from `etcd-data/*.json`, patches the image references, and `kubectl apply`s the manifests in sorted order |
| [`status.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/status.sh) | Lists pods / services / StatefulSets / Deployments in the namespace |
| [`logs.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/logs.sh), [`all_logs.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/all_logs.sh) | Tail pod logs |
| [`teardown.sh`](https://github.com/S26-Distributed-Capstone/Koop/tree/main/k8s-9/teardown.sh) | `kubectl delete namespace koopdb` |

### Typical workflow

```bash
# From the repo root, against the cluster configured in k8s-9/config.sh
k8s-9/build.sh         # build + push images
k8s-9/label-nodes.sh   # one-time per fresh k3s cluster
k8s-9/deploy.sh        # apply manifests
k8s-9/status.sh        # check pods are Ready
```

### Accessing the cluster

The nginx ingress exposes the QPs on `NodePort 30080`:

```bash
curl http://<any-node-ip>:30080/health
aws --endpoint-url=http://<any-node-ip>:30080 s3 ls
```

## Accessing the API

The Query Processors expose an S3-compatible API on ports `9001`, `9002`, and `9003`. You can point any S3 client to these endpoints.

**Example Health Check:**
```bash
curl http://localhost:9001/health
# Response: "API Gateway is healthy!"
```

**AWS CLI Configuration:**
To use the AWS CLI with KoopDB, configure a profile or pass endpoints explicitly:
```bash
aws --endpoint-url=http://localhost:9001 s3 mb s3://my-bucket
aws --endpoint-url=http://localhost:9001 s3 cp test-file.txt s3://my-bucket/
aws --endpoint-url=http://localhost:9001 s3 ls s3://my-bucket/
```
Note: Authentication is currently disabled, so any credentials will suffice.
