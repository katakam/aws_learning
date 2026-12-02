## 10-Minute Pre-Interview Cheat Sheet

> **Positioning in one breath:** "I'm a platform architect and engineering leader with 18 years across bare-metal private cloud, Kubernetes, Kafka-based revenue pipelines and zero-trust government cloud. At Singtel RE:AI I would run the Java, Spring Boot, Kafka, Kubernetes and SPA control plane through team leads. It would be metered, tenant-isolated, auditable and sovereign by design."

### The 6 Messages to Land

| # | Message | Proof Point (real, from CV) |
| :-- | :-- | :-- |
| 1 | I have built private cloud control planes before | Equinix Metal: Tinkerbell and Nutanix provisioning, Cluster API and Crossplane K8s provisioning, custom CRD with reconciliation for API gateway provisioning |
| 2 | Revenue-grade event pipelines are my home turf | Org-wide multi-tenant Kafka bus with schema compatibility checks and lag monitoring; billing-path log ingestion with no-data-loss and ordering guarantees |
| 3 | I scale reliability without downtime | Live monolith at 50,000 calls/sec decomposed with strangler fig and Kafka decoupling; availability 98% to 99.8% with zero downtime |
| 4 | Sovereign and compliance-first is how I design | MOH NAD zero-trust EKS on GCC CStack serving 25+ government apps; SPIFFE/SPIRE; 20+ IM8 controls validated |
| 5 | I lead through leads and govern with guardrails | Led teams up to 15 at Equinix; 5 to 10 engineer core platform team at MOH NAD; Architecture Review Board member; Backstage with OPA-gated self-service |
| 6 | I am honest about the bridge and I close it fast | Java hands-on peak at Java 5, so I frame Java 8 to 21+ and Spring Boot 3.x by architectural impact (Virtual Threads, Records, GC and container memory, Actuator probes) |

### Bridge Gaps: Say This Out Loud

- **Modern Java:** "My hands-on peak was Java 5, so I mandate standards at the architecture level: virtual threads for I/O-bound services, G1/ZGC sizing in containers, records and sealed types for domain contracts, and ArchUnit plus golden templates to enforce it."
- **Spring Boot 3.x:** "I govern it through internal starters, probes and graceful shutdown standards, Micrometer/OTel by default, and Resilience4j guardrails, the same pattern as the MOH common-code library."
- **GPU specifics:** "My scheduler and bare-metal lineage (Juniper device farm, Equinix Metal) maps directly to GPU quota, queueing and MIG/time-slicing policy. I own the control plane and partner with infra specialists on the fabric."

### The RE:AI Platform in One Glance

```mermaid
flowchart LR
    U["Tenant Users"] --> SPA["Self-Service SPA"]
    SPA --> BFF["BFF and API Gateway"]
    BFF --> CP["Control Plane APIs (Java, Spring Boot)"]
    CP --> K["Kafka Event Backbone"]
    CP --> PAR["Paragon Orchestration"]
    CP --> K8S["Kubernetes and GPU Clusters (H100, H200)"]
    K --> MET["Metering and Billing Pipeline"]
    K --> AUD["Audit and Compliance Store"]
    PAR --> PART["Partner GPU Capacity"]
```
*The control plane owns tenancy, quotas, lifecycle and metering. Kafka decouples it from billing and audit so revenue and compliance data stay lossless.*

### Last-Minute Checklist

- Lead each answer with the 30-second pitch, then trade-offs, then governance, then proof point.
- Name a metric from your CV in at least every second answer.
- Always tie back to: multi-tenancy, metering accuracy, sovereign AI (PDPA, ISO 27001, IM8), and operational stability.
- Ask the panel at least two questions from Module 09.
