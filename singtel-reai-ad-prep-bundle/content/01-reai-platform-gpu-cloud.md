---
id: module-01
number: "01"
title: "Singtel RE:AI Platform & GPU/AI Private Cloud Architecture"
short_title: "RE:AI & GPU Cloud"
badge: "Core Domain"
read_time: "20 min"
description: "Control vs data plane separation, multi-tenant GPU isolation, revenue-grade metering/billing, Paragon federation, and Sovereign AI compliance."
---

## Executive Summary

| Pillar | Core Architectural Principle | Singtel RE:AI Anchor | Vinod's Proof Point |
| :--- | :--- | :--- | :--- |
| Control vs Data Plane | Keep tenant-facing APIs, IAM, quota and billing in a control plane that never sits in the GPU hot path; the data plane keeps serving if the control plane degrades. | Portal, Spring Boot APIs and Paragon integration (control) vs H100/H200 clusters and vLLM/Triton endpoints (data) across GPUaaS, MaaS and TaaS. | Equinix Metal provisioning with a custom CRD and reconciliation logic, separating the API layer from bare-metal execution. |
| Multi-Tenant Isolation | Isolate in layers (compute, network, storage, IAM, KMS) and match isolation strength to tenant classification. | Government, FSI and Healthcare tenants sharing a GPU private cloud with MIG, VRF/network policy, per-tenant buckets and customer-managed keys. | MOH NAD zero-trust EKS on GCC CStack with 3 classification-isolated namespaces, SPIFFE/SPIRE and VPC Lattice. |
| Metering & Billing | Treat usage as a revenue ledger: at-least-once capture, idempotent processing, transactional outbox, and daily reconciliation against source of truth. | GPU-seconds for GPUaaS and LLM tokens for TaaS flowing through Kafka into rating and invoicing. | Equinix billing/orders portal APIs plus a billing-path ingestion pipeline with no-data-loss and ordering guarantees. |
| Capacity & Federation | Treat partner GPU capacity as just another pluggable provider behind a stable resource abstraction, with policy deciding placement. | Paragon orchestration unifying Singtel capacity with partner GPU clouds for burst. | Cluster API and Crossplane provider abstractions at Equinix Metal; Terraform providers in Go. |
| Sovereign AI & Compliance | Compliance is a design input: residency, auditability and key custody are enforced by architecture and policy-as-code, not by documents. | PDPA, ISO 27001, IM8, Singapore data residency, token-level audit logs, private endpoints. | MOH NAD platform validated against 20+ IM8 controls; caught audit-failing control-mapping errors. |
| Platform Product Leadership | Run the platform as a product: SLOs, self-service, roadmap tied to utilization and revenue, and clear build-vs-buy rules. | Self-service onboarding, quota management, usage dashboards, GPU utilization and margin. | Backstage IDP with OPA-gated self-service provisioning at MOH; led Internal Developer Platform delivery at Equinix. |

## Architecture & System Diagrams

```mermaid
flowchart TD
    subgraph SGU["Tenants and Operators"]
        U1["Tenant Admin (Portal SPA)"]
        U2["Developer (API and CLI)"]
        U3["Inference Client (OpenAI-style API)"]
    end

    subgraph CP["Control Plane (Spring Boot, Kafka, Postgres)"]
        BFF["Portal BFF"]
        API["Resource Lifecycle API"]
        IAM["IAM and RBAC (OIDC)"]
        QUOTA["Quota and Policy Engine (OPA)"]
        CAT["Model Catalog and Allowlists"]
        BILL["Metering, Rating and Billing"]
        AUD["Audit Ledger"]
        PAR["Paragon Adapter"]
    end

    subgraph DP["Data Plane (per-tenant isolated)"]
        GW["Inference Gateway (auth, routing, token counting)"]
        K8S["Kubernetes with GPU Operator, Kueue, MIG"]
        SRV["vLLM and Triton Model Servers"]
        NET["Tenant Network (VRF, Cilium, InfiniBand partitions)"]
        STO["Tenant Storage (object and parallel FS) with CMK"]
        DCGM["DCGM and OTel Telemetry Agents"]
    end

    subgraph EXT["Partner Capacity"]
        PART["Partner GPU Clouds via Paragon"]
    end

    U1 --> BFF
    U2 --> API
    BFF --> API
    API --> IAM
    API --> QUOTA
    API --> CAT
    API -->|"desired state (CRDs)"| K8S
    API --> PAR
    PAR -->|"burst placement"| PART
    U3 -->|"TLS and API key"| GW
    GW --> SRV
    K8S --> SRV
    K8S --- NET
    K8S --- STO
    GW -->|"token usage events"| BILL
    DCGM -->|"GPU-seconds events"| BILL
    API --> AUD
    GW --> AUD
```

*The control plane owns intent, identity, quota, catalog and money, while the data plane owns execution and keeps serving inference traffic even if the control plane is degraded. Only declarative desired state and asynchronous usage events cross the boundary, which keeps GPU hot paths free of control-plane dependencies.*

```mermaid
sequenceDiagram
    autonumber
    participant GPU as DCGM Collector per node
    participant GW as Inference Gateway
    participant OB as Outbox Table Postgres
    participant K as Kafka acks=all idempotent
    participant AGG as Usage Aggregator
    participant RATE as Rating and Billing Service
    participant REC as Reconciliation Job
    participant FIN as Invoice and ERP

    GPU->>K: GPU-second samples keyed by tenantId
    GW->>OB: Token usage row in same tx as request log
    OB->>K: Outbox relay publishes usage event
    K->>AGG: Consume with idempotency key eventId
    AGG->>AGG: Window and dedupe with tenant ordering
    AGG->>RATE: Hourly usage records
    RATE->>FIN: Rated charges and invoice lines
    REC->>K: Replay raw topic for the day
    REC->>RATE: Compare against rated totals
    REC-->>FIN: Variance report and adjustments
```

*Usage is captured at-least-once, deduplicated by event ID, partitioned by tenant for ordering, and rated downstream. A daily reconciliation job replays the raw topic against rated totals so billing drift is detected before invoices go out.*

## Associate Director Interview Q&As

### Q1.1: How would you separate the control plane from the data plane for GPUaaS, MaaS and TaaS, and why does it matter commercially?
- **Executive Answer (30-Second Pitch):** The control plane owns intent, identity, quota, catalog and billing; the data plane owns GPU execution and inference traffic. They meet only through declarative desired state and asynchronous usage events, so a portal outage never drops a customer's running training job or token stream. That separation is what lets us promise different SLOs for management APIs and for inference.
- **Architectural Breakdown & Trade-Offs:**
  - Control plane: Spring Boot APIs, Postgres, Kafka, OPA policy, Paragon adapter; consistency-first, 99.9% target, can tolerate brief unavailability.
  - Data plane: Kubernetes with GPU Operator, Kueue and MIG for GPUaaS; vLLM/Triton behind an inference gateway for MaaS and TaaS; availability-first and latency-sensitive.
  - Contract between planes: CRDs and reconciliation loops (desired vs actual state), so the data plane self-heals without calling home.
  - GPUaaS is control-plane heavy (provision, lifecycle), TaaS is data-plane heavy (every request); the gateway must authenticate and count tokens locally with cached policy, not call a central service per request.
  - Trade-off: more moving parts and eventual consistency for quota and usage, in exchange for blast-radius containment and independent scaling.
- **Associate Director Lens:** Map planes to team ownership: a Control Plane squad, a Data Plane/Infra squad, and a Metering squad, with versioned API and event contracts reviewed in the ARB so squads can ship independently.
- **Vinod's Proof Point:** At Equinix Metal I worked on bare-metal and Kubernetes cluster provisioning with Cluster API, Crossplane and a custom CRD with reconciliation logic for API gateway provisioning, which is the same declarative control-to-data-plane pattern. GPU-specific mechanics are an adjacent area I bridge from that base.
- **Follow-Up Trap:** **Probing Q:** What happens to a TaaS request if your control plane is down? - **Counter:** The gateway runs on cached tenant policy and keys with a bounded staleness window, buffers usage events locally to Kafka or an outbox, and only new provisioning and quota changes are blocked.

### Q1.2: How do you achieve strong multi-tenant isolation on a shared GPU private cloud across compute, network, storage, IAM and KMS?
- **Executive Answer (30-Second Pitch):** I layer isolation and pick the strength per tenant classification: dedicated nodes or MIG slices for compute, VRF plus network policy and InfiniBand partitioning for network, per-tenant buckets and volumes for storage, tenant-scoped OIDC/RBAC for IAM, and per-tenant customer-managed keys in KMS. Government and Healthcare tenants get hard isolation; lower-risk tenants can share more for utilization.
- **Architectural Breakdown & Trade-Offs:**
  - Compute: dedicated whole-GPU nodes (strongest) vs MIG (hardware-partitioned memory and fault isolation) vs time-slicing and MPS (best utilization, weakest isolation).
  - Network: per-tenant VRF/VLAN, Cilium or Calico policies default-deny, mTLS between services, and InfiniBand/RoCE partition keys so collective traffic cannot cross tenants.
  - Storage: per-tenant namespaces on parallel filesystem or object storage, encrypted with tenant CMK; checkpoints and datasets never share a bucket.
  - IAM and KMS: tenant-scoped roles, short-lived credentials, envelope encryption so key revocation renders tenant data unreadable.
  - Hard vs soft multi-tenancy: vCluster or dedicated clusters for regulated tenants, namespaces plus OPA/Kyverno for trusted ones; higher isolation costs utilization, so price tiers should reflect it.
- **Associate Director Lens:** Publish an isolation tier catalog (Dedicated, MIG, Shared) with security sign-off, so Sales sells only approved patterns and squads do not invent bespoke isolation per customer.
- **Vinod's Proof Point:** At MOH NAD I was sole architecture authority for a zero-trust EKS platform on GCC CStack serving 25+ government apps, with 3 classification-isolated namespaces, VPC Lattice, SPIFFE/SPIRE and IRSA/Pod Identity. GPU partitioning itself (MIG, time-slicing) is a bridge area built on that isolation thinking.
- **Follow-Up Trap:** **Probing Q:** Is MIG good enough isolation for a bank and a government agency on the same GPU? - **Counter:** MIG isolates memory and compute at hardware level, but shared NVLink, drivers and host kernel remain a residual risk, so for cross-classification tenants I would require dedicated nodes and use MIG only within one trust domain.

### Q1.3: Walk me through designing a revenue-grade metering and billing pipeline for GPU-seconds and LLM tokens.
- **Executive Answer (30-Second Pitch):** Capture usage at the source as immutable events with unique IDs, publish through a transactional outbox to Kafka with acks=all and idempotent producers, partition by tenant, aggregate idempotently, rate downstream, and reconcile daily against raw data and independent GPU telemetry. The rule is that billing may be late but must never be wrong or lost.
- **Architectural Breakdown & Trade-Offs:**
  - Sources: DCGM and Kubernetes allocation records for GPU-seconds (allocated time, not just utilized time); inference gateway for input and output tokens per model and tenant.
  - Delivery: at-least-once plus idempotent consumers and a unique eventId is simpler and more robust than end-to-end exactly-once; transactional outbox removes the dual-write gap between DB and Kafka.
  - Ordering: partition key tenantId (or tenantId plus resourceId) preserves per-tenant order; watch for hot partitions from large tenants.
  - Governance: Schema Registry with backward-compatible Avro/Protobuf, dead letter topics for poison events, consumer lag SLO alerts, and raw topic retention long enough to replay.
  - Reconciliation: daily job compares raw events, rated totals and independent infrastructure counters, with a variance threshold that blocks invoice release.
- **Associate Director Lens:** Finance, Product and Engineering must agree on the unit definitions and rounding rules up front; I would make the metering schema a governed contract owned by one squad and audited by Finance.
- **Vinod's Proof Point:** At Equinix Metal I owned billing/orders portal APIs and built a billing-path log ingestion pipeline with no-data-loss and ordering guarantees, plus an org-wide multi-tenant Kafka event bus with schema compatibility checks and lag monitoring.
- **Follow-Up Trap:** **Probing Q:** Why not just use Kafka exactly-once semantics and skip reconciliation? - **Counter:** EOS only covers the Kafka-to-Kafka hop; clock skew, collector crashes, and upstream bugs still cause drift, so independent reconciliation is the real safety net for revenue.

### Q1.4: How would you handle GPU capacity bursts and partner-cloud federation through the Paragon orchestration model?
- **Executive Answer (30-Second Pitch):** I treat Paragon as the federation layer and put a stable provider abstraction behind our control plane, so partner GPU capacity is just another placement target. A policy engine decides what may burst, with residency, classification and cost as hard constraints, and metering stays uniform regardless of where the GPU physically sits.
- **Architectural Breakdown & Trade-Offs:**
  - Provider abstraction: one resource model (cluster, node pool, endpoint) with adapters per backend; Cluster API/Crossplane-style providers keep partner specifics out of the core.
  - Placement policy: sovereign or regulated tenants are pinned to Singapore capacity; only non-sensitive or consented workloads may burst to partners such as Nscale, Vultr or GMI Cloud.
  - Data gravity: bursting training means moving datasets and checkpoints, so egress cost, bandwidth and residency often decide more than GPU price.
  - Billing and audit: partner usage must flow through the same metering pipeline with the provider tagged, and partner invoices reconciled against our records for margin.
  - Trade-off: burst improves utilization and sales agility but adds a security surface, latency variance and a weaker isolation story; make it opt-in per tenant.
- **Associate Director Lens:** Federation is a commercial and legal decision as much as technical; I would align Product, Legal, Security and Partnerships on a burst policy and give Engineering a clear allowlist of partners and workload types.
- **Vinod's Proof Point:** At Equinix Metal I worked with Cluster API, Crossplane and Go Terraform providers, which are provider-abstraction patterns over heterogeneous infrastructure. I have not run partner GPU federation itself, so I frame this as an adjacent pattern.
- **Follow-Up Trap:** **Probing Q:** A government tenant asks for burst during a model training deadline; what do you say? - **Counter:** Default no for burst outside Singapore; offer reserved or pre-provisioned in-country capacity, queueing with priority, or a partner only if they are inside an approved sovereign boundary with the same controls.

### Q1.5: How do you architect Sovereign AI on RE:AI: PDPA, data residency, token-level auditability and private endpoints?
- **Executive Answer (30-Second Pitch):** Sovereignty is enforced by architecture: Singapore-only regions for data and keys, customer-managed encryption keys, private endpoints with no public inference path, and an append-only token-level audit ledger. Policy-as-code makes these controls testable and evidence-ready for ISO 27001, PDPA and IM8 audits.
- **Architectural Breakdown & Trade-Offs:**
  - Residency: data, model weights, logs and KMS keys stay in-country; replication and backup targets are checked by policy before creation.
  - Key custody: per-tenant CMK with envelope encryption; revocation or crypto-shredding proves deletion; HSM-backed for regulated tenants.
  - Private access: private endpoints or dedicated links, no internet-facing inference for sensitive tenants, with an air-gapped option where required.
  - Token-level audit: record tenant, user, model, version, token counts and request hash; avoid storing raw prompts unless the tenant opts in, balancing auditability against PDPA data minimization.
  - Governance: model allowlists per tenant, RBAC on catalog, and immutable audit storage with retention aligned to regulation.
- **Associate Director Lens:** I would create a compliance control matrix owned jointly with Security and GRC, mapping each control to an automated check and evidence source, so audits are a report and not a project.
- **Vinod's Proof Point:** At MOH NAD I validated the platform against 20+ IM8 controls, caught audit-failing control-mapping errors, and implemented SPIFFE/SPIRE zero-trust and a common library with encryption SDK and audit logging.
- **Follow-Up Trap:** **Probing Q:** Regulators want full audit of what the model said; why not log every prompt and response? - **Counter:** That creates a PDPA liability and a large sensitive data store; log metadata and hashes by default and make full content capture an explicit, tenant-keyed, time-limited option.

### Q1.6: How do you design quota enforcement for GPUs and tokens without hurting tenant experience or utilization?
- **Executive Answer (30-Second Pitch):** Use two layers: hard admission control in the control plane for provisioned resources (GPU counts, cluster size), and soft near-real-time rate limits at the gateway for tokens per minute and concurrency. Quotas are tenant contracts, visible in the portal, with burst credits and priority classes so utilization stays high.
- **Architectural Breakdown & Trade-Offs:**
  - Provisioned quota: checked transactionally at API admission, backed by Kueue ClusterQueues and resource quotas to enforce on the cluster side.
  - Consumption quota: token buckets at the gateway using local counters synced asynchronously; accept small overshoot to avoid a per-request central call.
  - Fairness: weighted fair sharing, borrowing and preemption in Kueue so idle reserved capacity can be lent to lower-priority jobs.
  - Visibility: usage dashboards and threshold notifications at 80 and 100 percent, with self-service quota increase requests routed to approval.
  - Trade-off: strict quotas protect revenue and neighbors but strand capacity; borrowing improves utilization but needs clear preemption rules.
- **Associate Director Lens:** Quota policy is a product decision involving Sales, Finance and Support; I would put limits and escalation paths in a single policy service rather than scattered across squads.
- **Vinod's Proof Point:** At Juniper I built a device farm scheduler with reservation queues, priority allocation and timeout release, which closely resembles GPU quota, priority and reclaim logic. At Equinix I also owned portal APIs serving millions of requests a day.
- **Follow-Up Trap:** **Probing Q:** A tenant is at quota but GPUs are idle; do you still block them? - **Counter:** Allow borrowing of idle capacity as preemptible work with a clear SLA, and reclaim through preemption when the owning tenant needs it back.

### Q1.7: How would you design tenant onboarding so a new enterprise or government customer is productive in days, not weeks?
- **Executive Answer (30-Second Pitch):** Onboarding is a workflow-driven, policy-gated, declarative provisioning flow: a portal or API request creates a tenant record, and automation provisions identity, namespaces, network, storage, keys, quotas and billing accounts from templates. Manual steps are limited to commercial and compliance approvals.
- **Architectural Breakdown & Trade-Offs:**
  - Tenant as code: a Tenant CRD or manifest stored in Git, reconciled by operators, giving repeatability and an audit trail.
  - Templates by isolation tier: Dedicated, MIG and Shared blueprints approved by Security, avoiding bespoke builds.
  - Guardrails: OPA-gated self-service so a tenant admin can only create allowed resources and models.
  - Billing readiness: create the billing account, rate plan and metering tags at tenant creation so no usage is ever unattributed.
  - Trade-off: heavy automation takes upfront investment; start with the top two tenant archetypes and keep a manual escape hatch with the same audit trail.
- **Associate Director Lens:** Define onboarding lead time as a platform KPI shared with Sales and Customer Success, and track the funnel so each blocked step has an owning squad.
- **Vinod's Proof Point:** At MOH NAD I delivered a Backstage IDP with OPA-gated self-service provisioning and tiered common-code libraries; at Equinix I led Internal Developer Platform delivery.
- **Follow-Up Trap:** **Probing Q:** Sales promised a custom environment next week; how do you handle it? - **Counter:** Map it to the closest blueprint, deliver that first, and treat the delta as a reviewed exception with a cost and security assessment rather than a one-off fork.

### Q1.8: What SLOs would you set for the RE:AI platform, and how do you govern them across squads?
- **Executive Answer (30-Second Pitch):** Set SLOs per plane and per product: control-plane API availability and latency, provisioning lead time, inference availability with TTFT and tokens-per-second targets, and metering accuracy and freshness. Error budgets drive release and reliability priorities, and customer-facing SLAs are looser than internal SLOs.
- **Architectural Breakdown & Trade-Offs:**
  - Control plane: 99.9% API availability and p95 latency targets, plus time to provision a cluster or endpoint.
  - Data plane: inference availability, TTFT and inter-token latency, GPU node health, and job start delay from queue.
  - Metering: completeness (events captured vs expected), freshness (usage visible within minutes), and reconciliation variance under a defined threshold.
  - Measurement: DCGM GPU metrics, OpenTelemetry traces and Prometheus, with SLIs defined once in a shared library.
  - Trade-off: tight inference SLOs need spare capacity, which lowers utilization and margin; tier SLOs by price.
- **Associate Director Lens:** I would run a monthly service review where each squad presents SLO attainment and error budget burn, and freeze feature releases for squads that exhaust their budget.
- **Vinod's Proof Point:** At Equinix I owned billing/orders portal APIs with a 99.5% SLO and raised a decomposed live monolith from 98% to 99.8% availability at 50,000 calls/sec with zero downtime.
- **Follow-Up Trap:** **Probing Q:** Product wants 99.99% for TaaS; is that realistic? - **Counter:** Only with multi-site active-active inference, spare GPU headroom and a priced premium tier; I would show the cost per extra nine and let Product choose which customers justify it.

### Q1.9: When do you build vs buy components of the AI cloud, such as the scheduler, model serving, gateway and billing?
- **Executive Answer (30-Second Pitch):** Build what differentiates RE:AI commercially and sovereignly: the control plane, tenant model, metering and compliance layer. Adopt open source or vendor components for commodity layers like Kubernetes, GPU Operator, Kueue, vLLM and Kafka, wrapped behind our own interfaces to limit lock-in.
- **Architectural Breakdown & Trade-Offs:**
  - Build: tenant and quota model, Paragon integration, metering and rating rules, audit ledger, because they encode business and sovereignty rules.
  - Adopt: Kubernetes, NVIDIA GPU Operator, Kueue or Volcano, vLLM/Triton, Schema Registry, Backstage; avoid reinventing mature projects.
  - Buy selectively: invoicing and ERP, KMS/HSM, and observability backends where support and compliance certification matter.
  - Decision criteria: differentiation, time to market, operational burden, exit cost, and sovereignty fit.
  - Trade-off: open source lowers license cost but requires skilled operators; vendor products speed delivery but can conflict with air-gapped and residency needs.
- **Associate Director Lens:** Record decisions as ADRs with an explicit reversal trigger and review them in the ARB, so teams avoid both not-invented-here and tool sprawl.
- **Vinod's Proof Point:** At Equinix Metal we used Tinkerbell, Nutanix, Cluster API and Crossplane while building our own custom CRD and APIs on top, and I served on the Architecture Review Board.
- **Follow-Up Trap:** **Probing Q:** Why not just buy a commercial billing platform for everything? - **Counter:** Buy the invoicing and ERP back end, but keep metering and rating logic ours, since GPU-second and token pricing models change quickly and accuracy is our revenue risk.

### Q1.10: What would your 12-month platform roadmap look like as Associate Director, Product Engineering?
- **Executive Answer (30-Second Pitch):** First 90 days: stabilize and measure, covering metering accuracy, SLOs, onboarding lead time and GPU utilization baselines. Next: self-service and quota, then multi-tenant hardening and Paragon burst, and finally marketplace-style MaaS and TaaS features, always sequenced by revenue and risk.
- **Architectural Breakdown & Trade-Offs:**
  - Quarter 1: baseline metrics, reconcile billing, define isolation tiers, publish API and event contracts.
  - Quarter 2: self-service onboarding, quota service and usage dashboards in the portal.
  - Quarter 3: Paragon-based burst with policy controls, plus compliance automation for ISO 27001 and PDPA evidence.
  - Quarter 4: model catalog, routing and advanced TaaS governance, cost and margin analytics.
  - Trade-off: features win deals but reliability and metering protect revenue; reserve a fixed share of capacity for platform debt.
- **Associate Director Lens:** I would lead through team leads with OKRs tied to utilization, onboarding time, SLO attainment and billing accuracy, and keep a lightweight RFC process so squads own decisions within guardrails.
- **Vinod's Proof Point:** At Equinix I led teams of up to 15 engineers and delivered the IDP; at MOH NAD I led a 5 to 10 engineer core platform team as sole architecture authority.
- **Follow-Up Trap:** **Probing Q:** Sales wants three custom features that break your roadmap; what do you do? - **Counter:** Score each by revenue, reuse and risk, say yes to those that generalize into the platform, and offer a dated alternative or a partner solution for the rest.
