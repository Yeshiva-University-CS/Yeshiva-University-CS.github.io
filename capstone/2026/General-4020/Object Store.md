# Distributed Object Store
**Team Members:** Michael Kupferstein, Eitan Leitner, Yonatan Ginsburg
## Overview
KoopDB is a distributed, S3-compatible object store. Objects are split into Reed-Solomon erasure-coded shards and spread across a cluster of storage nodes; mutations are ordered through Kafka and persisted in RocksDB on each node. A stateless Query Processor fronts the cluster with the S3 HTTP API.

## Project Plan
- [Scope (scenarios covered)](KoopDB-Object-Store/scope.md)
- [Distributed System Challenges](KoopDB-Object-Store/challenges.md)
- [Workflow Diagrams](KoopDB-Object-Store/workflow.md)
- [Software Architecture Diagrams](KoopDB-Object-Store/architecture.md)
- [Tools & Technologies](KoopDB-Object-Store/technologies.md)
## Installation and Usage Guide
- [Installation Instructions](KoopDB-Object-Store/installation.md)
- [API and Usage Documentation](KoopDB-Object-Store/api.md)
