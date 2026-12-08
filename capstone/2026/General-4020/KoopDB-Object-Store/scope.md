# Project Scope

## In Scope

The KoopDB project focuses on building a **distributed, fault-tolerant object storage system** compatible with a subset of the Amazon S3 API. The primary goals are to demonstrate advanced distributed systems concepts such as erasure coding, consensus-based metadata management, and high availability.

### Core Features
- **S3 Compatibility:** Support for standard S3 tools (like AWS CLI and SDKs) for fundamental operations.
- **Distributed Architecture:** A horizontally scaled cluster of Query Processors (stateless gateways) and Storage Nodes, with no single coordinator on the data path.
- **Fault Tolerance:** Data is sharded using **Reed-Solomon erasure coding**, allowing the system to survive node failures without data loss.
- **Metadata Management:** Centralized, consistent metadata storage using **Etcd** to manage partition maps.
- **Multipart Uploads:** Support for uploading large objects in parts, reassembled upon completion.

### Supported Operations
- **Buckets:** Create, Delete, List, Head, List Buckets.
- **Objects:** Put, Get, Head, Delete.
- **Multipart:** Initiate, Upload Part, Complete, Abort.

## Out of Scope

While KoopDB mimics S3, it is not a full replacement. The following features are explicitly out of scope for this version:

- **Repartitioning/moving data**: While repartitioning and moving data around is essential for scalability, we are not doing this here due to project complexity. The data model supports it in principle — partitions are virtual and the partition→erasure-set mapping is held in Etcd — but the runtime path for dynamic reconfiguration (data movement, live re-routing on watch events) is not implemented.
- **Authentication/Authorization:** No IAM, ACLs, or signed URL validation (access is open/anonymous).
- **Advanced S3 Features:** Object Versioning, Lifecycle Policies, Server-Side Encryption, Object Tagging, BitTorrent support.
- **HTTPS/TLS:** Traffic is currently HTTP-only.
