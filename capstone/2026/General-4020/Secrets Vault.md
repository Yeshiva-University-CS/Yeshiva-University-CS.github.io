# Distributed Secrets Vault

**Team Members:** [Noam Ben Simon](https://github.com/NoamBenS), [Max Franklin](https://github.com/MaxFdev), [Ari Krakauer](https://github.com/akrakauer), [Jesse Langer](https://github.com/jesselanger2)

## Overview

The Distributed Secrets Vault is a leaderless cluster system where secrets are split using Shamir's Secret Sharing for safe storage and versatile recovery. Security comes from shard distribution, as opposed to traditional key management. Our team's goal is in implementing a backend system to serve as the distributed cluster for shards. This would also include distributed storage of relevant associated metadata. Our team has also set out to create a client system for interacting with this, allowing for quick adoption and interaction outside of just our pedagogic use-case.

## Project Plan

- [Scope (scenarios covered)](Distributed-Secrets-Vault/scope.md)
- [Distributed System Challenges](Distributed-Secrets-Vault/challenges.md)
- [Workflow Diagrams](Distributed-Secrets-Vault/crud)
- [Software Architecture Diagrams](Distributed-Secrets-Vault/architecture.md)
- [Tools & Technologies](Distributed-Secrets-Vault/technologies.md)

## Installation and Usage Guide

- [Installation Instructions](Distributed-Secrets-Vault/docker.md)
- [API and Usage Documentation](Distributed-Secrets-Vault/api.md)
- [DSV Client Repository](https://github.com/S26-Distributed-Capstone/DSVClient)
