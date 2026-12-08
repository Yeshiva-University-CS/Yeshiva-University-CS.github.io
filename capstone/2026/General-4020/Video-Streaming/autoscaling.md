# Autoscaling

This document describes the Kubernetes autoscaling behavior implemented in this repository.

For deployment setup, see [docs/installation.md](https://github.com/S26-Distributed-Capstone/Video-Streaming/blob/main/docs/installation.md).
For architecture context, see [docs/architecture.md](https://github.com/S26-Distributed-Capstone/Video-Streaming/blob/main/docs/architecture.md).

## Overview

The project includes a Python autoscaler that manages processing capacity in Kubernetes.

It does not scale every service. It specifically manages the processing path by:

- watching RabbitMQ queue depth
- checking processing backlog state
- adjusting the processing `StatefulSet` replica count
- cordoning and uncordoning eligible worker nodes

The autoscaler is deployed by the Helm chart in `k8s/` as its own Kubernetes workload.

## What It Scales

The autoscaler targets the processing workload only.

- `upload-service`, `status-service`, and `streaming-service` are not autoscaled by this component
- `processing-service` is the workload whose capacity is adjusted
- eligible worker nodes are selected through the Kubernetes label selector configuration

## How It Works

At a high level, the autoscaler does the following:

1. reads queue depth from RabbitMQ management data
2. checks whether processing still has active backlog work
3. decides whether to scale up, scale down, or do nothing
4. reconciles processing replicas to the active topology
5. cordons or uncordons worker nodes when scaling requires it

Scale-down is intentionally conservative so spool uploads and in-flight recovery work can drain before more capacity is removed.

## Startup Behavior

Autoscaling starts paused/off by default.

While paused:

- scaling decisions are skipped
- the autoscaler keeps the processing path at the configured baseline
- processing nodes are not actively scaled by queue pressure

When resumed, the autoscaler restores or enforces the configured active-node target and then begins normal polling-based scaling.

## Control Endpoints

In Kubernetes, the upload service proxies autoscaler controls through these routes:

- `GET /autoscaler/status`
- `POST /autoscaler/resume`
- `POST /autoscaler/pause`

The autoscaler itself listens on port `8084` inside the cluster.

## Main Configuration

The main autoscaler settings live in `k8s/values.yaml` under `autoscaler`.

Important settings include:

- `replicas`
- `totalNodes`
- `minActiveNodes`
- `replicasPerNode`
- `replicasPerCpu`
- `scaleUpThreshold`
- `scaleDownThreshold`
- `maxScaleUpStep`
- `maxScaleDownStep`
- `pollIntervalSeconds`
- `scaleCooldownSeconds`
- `scaleDownIdlePolls`
- `nodeLabelSelector`

Related scheduling settings live under:

- `scheduling.processing`
- `scheduling.app`
- `scheduling.infra`

## Kubernetes Resources

The Helm chart creates autoscaler-specific resources for:

- the autoscaler `Deployment`
- the autoscaler `Service`
- the autoscaler `ServiceAccount`
- the autoscaler RBAC bindings needed to inspect and patch nodes, inspect pods, evict pods, work with leases, and update the processing `StatefulSet`

## Operational Notes

- `processing-service` runs as a `StatefulSet`, not a `Deployment`
- the processing spool is local ephemeral storage mounted at `/app/processing-spool`
- the autoscaler uses worker-node labels to decide which nodes it may manage
- startup and rollout behavior still depends on the rest of the Kubernetes environment being healthy, especially RabbitMQ, Postgres, and MinIO

## Scope

This autoscaler is a project-specific operational component for the Kubernetes deployment in this repository.

It is not a generic cluster autoscaler and it does not replace Kubernetes built-in autoscaling features.
