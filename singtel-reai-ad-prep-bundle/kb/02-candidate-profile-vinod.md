# Candidate Profile & JD Fit Matrix — Vinod Katakam

## Core Identity
- **Experience:** 18 years in distributed systems, bare-metal/private cloud, Kubernetes platforms, enterprise APIs, and zero-trust government cloud.
- **Leadership:** Led teams up to 15 engineers (Equinix) and 5–10 engineer core platform team (MOH NAD); Architecture Review Board member.
- **Certifications:** AWS Certified Solutions Architect – Professional & Associate.

## High-Impact Proof Points (Use Across Answers & STAR Stories)
1. **MOH Singapore (NAD) — Apr 2024–Present (Senior Solutions Manager / Solutions Architect)**
   - Sole architecture authority for zero-trust EKS platform on Singapore GCC CStack serving 25+ government apps (VPC Lattice, 3 classification-isolated namespaces, no internet-zone workloads).
   - Security & compliance: SPIFFE/SPIRE + IRSA/Pod Identity, validated against 20+ IM8 controls (caught audit-failing control-mapping errors).
   - AI / Data Platform: Architected HA analytics platform (Glue, Kinesis, Spark, Databricks), MLOps with shadow deployments, and Graph RAG.
   - Governance-as-a-Product: Backstage IDP with OPA-gated self-service provisioning and tiered common-code library (auth, encryption SDK, audit logging).
2. **Equinix Asia Pacific / Equinix Metal — May 2018–Dec 2023 (Principal Engineer)**
   - **Private Cloud / Bare-Metal:** Equinix Metal compute provisioning (Tinkerbell, Nutanix), K8s cluster provisioning (Cluster API, Crossplane), custom CRD with reconciliation logic for API gateway provisioning, Go Terraform providers.
   - **Scale & Reliability:** Owned billing/orders portal APIs (millions req/day, parallel API versions, 99.5% SLO). Decomposed live monolith at 50,000 calls/sec (strangler fig + Kafka decoupling), raising availability from 98% -> 99.8% with zero downtime.
   - **Kafka & Revenue-Critical Pipelines:** Built org-wide multi-tenant Kafka event bus (schema compatibility checks, lag monitoring) eliminating a class of cross-team incidents; built billing-path log ingestion pipeline with no-data-loss & ordering guarantees.
   - **Observability & IDP:** Early adopter of Istio + distributed tracing (Zipkin, Fluentd, Kafka); zero-code-change common logging framework across Java/Scala/Node.js/Python; led Internal Developer Platform delivery.
   - **AI/SRE:** Directed 2023 LLaMA-based agentic AI pilot for SRE operations + semantic search caching.
3. **NITYO (Equinix) & Juniper Networks — 2013–2018**
   - Java Spring Boot + FastAPI monolith-to-microservices migration; Postgres query tuning (~10% faster APIs).
   - Juniper: Private cloud test platform (OpenStack, Java Spring MVC, Node.js), device farm scheduler (reservation queues, priority allocation, timeout release — very analogous to GPU scheduling/quotas!).

## Strength vs. Bridge-Gap Matrix (vs. Singtel RE:AI JD)
| JD Area | Vinod's Current Level | Interview Strategy |
| :--- | :--- | :--- |
| **Private Cloud / Bare-Metal / K8s** | **Superpower** (Equinix Metal, Tinkerbell, CAPI, Crossplane, EKS, Istio, OpenStack) | Lead with concrete platform architecture & multi-tenancy patterns. |
| **Kafka & Event-Driven** | **Superpower** (Org-wide multi-tenant bus, billing-path ordering/durability) | Emphasize governance, schema evolution, partitioning, metering/billing reliability. |
| **Security, Compliance & Sovereign Cloud** | **Superpower** (IM8, GCC, SPIFFE/SPIRE, OPA, Zero-Trust) | Map directly to Singtel RE:AI Sovereign AI, PDPA, ISO 27001, tenant isolation. |
| **AI / GPU Infrastructure** | **Strong Adjacent** (MLOps, Graph RAG, LLaMA SRE, bare-metal Metal + Juniper device scheduler) | Bridge bare-metal + scheduler experience into GPU-specific mechanics (MIG, time-slicing, NVIDIA GPU Operator, RDMA/InfiniBand, Slurm vs K8s/Kueue, vLLM/Triton). |
| **Modern Java (8–21+)** | **Bridge Priority** (Hands-on peak at Java 5; deep distributed systems mastery) | Focus on architectural impact of Java 8–21+ (Streams/Lambdas, Records, Virtual Threads/Loom, ZGC/G1GC, container-aware JVM memory). Never get dragged into syntax trivia. |
| **Spring Boot (3.x)** | **Bridge Priority** (Used Spring MVC & early Spring Boot; needs modern production framing) | Master auto-configuration, IoC/AOP trade-offs, Spring Data JPA N+1, Actuator/K8s probes/graceful shutdown, Spring Security/OAuth2, Micrometer/OTel, Resilience4j, Spring Kafka. |
| **Modern SPA Frontend** | **Architectural Oversight** (Node.js/TS familiarity, API-first) | Focus on BFF pattern, OpenAPI/contract testing, auth (OIDC/PKCE), micro-frontends vs modular monolith SPA, performance/observability, not React hook syntax. |
| **AD Leadership (Managing via Leads)** | **Strong** (Led up to 15, ARB, cross-functional matrix) | Emphasize scaling through Team Leads (skip-levels, delegation, RFC/ADR governance, DORA metrics, incident command, roadmap trade-offs). |
