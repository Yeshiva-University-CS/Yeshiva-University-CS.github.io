# KoopDB — Documentation Index

**Team Members:** Koop, Eitan, Yonatan

## Overview

KoopDB is a distributed, S3-compatible object store. Objects are split into Reed-Solomon erasure-coded shards and spread across a cluster of storage nodes; mutations are ordered through Kafka and persisted in RocksDB on each node. A stateless Query Processor fronts the cluster with the S3 HTTP API.

For a top-level summary of features and the system topology, see the project [README](../../../README.md).

## Project Plan

- [Scope (scenarios covered)](02-scope.md)
- [Distributed System Challenges](03-challenges.md)
- [Workflow Diagrams](05-workflow.md)
- [Software Architecture](04-architecture.md)
- [Tools & Technologies](06-technologies.md)

## Installation and Usage Guide

- [Installation Instructions](07-installation.md)
- [API and Usage Documentation](08-api.md)
- [Query Processor (API Gateway) module README](../../../query-processor/README.md)
