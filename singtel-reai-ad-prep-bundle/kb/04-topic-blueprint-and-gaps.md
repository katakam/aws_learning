# Master Q&A Syllabus (9 Modules)

## Module 01: Singtel RE:AI Platform & GPU/AI Private Cloud Architecture
- Control plane vs. data plane separation for GPUaaS / MaaS / TaaS.
- Multi-tenant isolation on shared GPU private cloud (compute, network, storage, IAM, KMS).
- Designing a revenue-grade metering & billing pipeline for GPU-seconds and LLM tokens.
- Handling GPU capacity burst / partner cloud federation (Paragon orchestration model).
- Sovereign AI architecture (PDPA, data residency, token-level auditability, air-gapped/private endpoints).

## Module 02: Modern Java (Java 5 -> Java 21+ Architectural Bridge)
- **Java 8:** Lambdas, Functional Interfaces, Streams API (lazy evaluation, parallel stream pitfalls in shared ForkJoinPool), `Optional`, `CompletableFuture`.
- **Java 11–17:** `var`, Modules (JPMS) conceptual impact, `Records` (immutable DTOs), `Sealed Classes` (domain modeling), Text Blocks, Switch Expressions.
- **Java 21 (LTS):** **Virtual Threads (Project Loom)** — how they replace complex reactive/WebFlux stacks for high-concurrency I/O services, pinning pitfalls (`synchronized`), when to still use reactive.
- **JVM in Containers & Modern GC:** Container-aware memory (`MaxRAMPercentage`), G1GC vs ZGC (sub-ms pauses for latency-sensitive APIs), CDS/AOT & startup time trade-offs.

## Module 03: Spring Boot 3.x in Production & Microservices
- How Auto-Configuration & Starters work under the hood (and how to govern custom internal starters across teams).
- IoC / Dependency Injection, AOP proxies (why `@Transactional` self-invocation fails).
- **Spring Data JPA / Hibernate:** N+1 query problem, connection pooling (HikariCP), read/write splitting, pagination at scale, optimistic vs pessimistic locking.
- **Kubernetes Production Readiness:** Spring Boot Actuator, `/health/liveness` vs `/health/readiness`, graceful shutdown, externalized config (ConfigMaps/Secrets/Vault).
- **Resilience & Security:** Resilience4j (circuit breakers, bulkheads, rate limiters), Spring Security with OAuth2/OIDC/JWT, multi-tenant context propagation.
- **Observability:** Micrometer + OpenTelemetry (traces, metrics, structured logs).
- **Spring MVC (with Virtual Threads) vs Spring WebFlux:** Architectural decision framework for ADs.

## Module 04: Event-Driven Architecture & Kafka at Scale
- Kafka internals at architect depth: partitions, consumer groups, ISR, `acks=all`, `min.insync.replicas`, idempotent & transactional producers.
- Ordering vs. throughput trade-offs (partition key design for tenant/billing events).
- Exactly-once semantics (EOS) vs. at-least-once + idempotent consumers + Transactional Outbox pattern.
- Schema Registry (Avro/Protobuf) & backward/forward compatibility governance across teams.
- Dead Letter Topics (DLT), poison pills, retry topics, consumer lag alerting, and multi-tenant isolation/quotas.
- Spring Kafka architectural patterns (concurrency, error handlers, manual acks).

## Module 05: Kubernetes, Private Cloud & GPU Scheduling
- K8s control plane & operator pattern (CRDs, reconciliation loops — connect to Equinix Metal/Crossplane/CAPI).
- **GPU on K8s:** NVIDIA GPU Operator, device plugins, MIG (Multi-Instance GPU) vs Time-Slicing vs MPS (trade-offs for isolation vs utilization).
- **AI Job Scheduling:** Gang scheduling (Kueue / Volcano) for distributed training vs. K8s Deployment/KServe/vLLM for inference; Slurm vs Kubernetes trade-offs.
- Networking & Storage for AI: RDMA / InfiniBand / RoCE, GPUDirect, high-throughput parallel storage (Lustre/WEKA/NVMe) vs object storage (S3-compatible) for checkpoints/datasets.
- Multi-tenancy: Hard vs soft multi-tenancy (vCluster / Cluster API / namespace isolation + Cilium/Istio + OPA/Kyverno).

## Module 06: Modern SPA Frontend Architecture & API Contracts
- SPA architecture for enterprise cloud portals (React/TypeScript ecosystem, state management, SSR/CSR trade-offs).
- BFF (Backend-for-Frontend) pattern vs direct API Gateway aggregation.
- API governance: OpenAPI/contract-first design, parallel versioning, deprecation policy.
- Security for SPAs: OAuth2 Authorization Code Flow + PKCE, BFF token handling (avoiding tokens in localStorage), CORS, CSP.
- Scaling frontend across multiple squads: Modular monolith SPA vs Micro-frontends (when MFE is overkill).

## Module 07: CI/CD, Observability, Security, Compliance & SRE
- Enterprise CI/CD & GitOps (ArgoCD, progressive delivery: canary/blue-green, automated quality & security gates).
- Observability stack for AI platforms: App metrics (OTel/Prometheus) + GPU telemetry (NVIDIA DCGM) + LLM metrics (TTFT, tokens/sec, KV-cache).
- Zero-trust & compliance in private cloud (SPIFFE/SPIRE, mTLS, Vault/KMS, ISO 27001, PDPA, audit trails).
- Incident management, blameless RCA, error budgets, SLOs, and GameDays.

## Module 08: Associate Director Leadership, Multi-Team Delivery & Stakeholder Scenarios
- **Leading through Team Leads:** Transitioning from hands-on Principal/Architect to managing managers/leads without micromanaging or losing technical pulse.
- **Architectural Governance:** Running RFCs/ADRs, Architecture Review Boards, balancing autonomy vs standardization.
- **Matrixed Stakeholder Management:** Aligning Product, Infra/DC Ops, Security, and Sales/Enterprise customers when priorities clash.
- **Delivery & Risk:** Managing slippages, tech debt vs feature velocity, resource/capacity planning, hiring & leveling leads.
- **8 Ready-to-Use STAR Stories** mapped directly from Vinod's CV (Equinix monolith decomposition, Kafka org-wide bus, MOH zero-trust audit catch, Backstage IDP governance, Metal billing pipeline, Juniper device farm).

## Module 09: Rapid-Fire Cheat Sheet & Questions to Ask Interviewers
- 1-page Java 5 -> 21 cheat table.
- 1-page Spring Boot + Kafka + K8s GPU cheat table.
- Strategic, high-signal questions Vinod should ask the Singtel RE:AI hiring panel (VP Engineering, Product, Infra/Platform leads).
