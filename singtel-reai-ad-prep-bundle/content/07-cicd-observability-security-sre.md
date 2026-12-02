---
id: module-07
number: "07"
title: "CI/CD, Observability, Security, Compliance & SRE"
short_title: "CI/CD, SecOps & SRE"
badge: "Superpower"
read_time: "20 min"
description: "GitOps/ArgoCD progressive delivery, full-stack AI observability (OTel + NVIDIA DCGM + LLM metrics), Zero-Trust/SPIFFE/PDPA/ISO 27001, and incident command/SLOs/GameDays."
---

## Executive Summary

| Capability | Core Architectural Standard | Singtel RE:AI Context | Vinod's Proof Point |
| :--- | :--- | :--- | :--- |
| **CI/CD & GitOps** | Git as single source of truth, ArgoCD reconciliation, progressive delivery (canary/blue-green) behind automated quality and security gates | Releases to a multi-tenant GPU cloud must not disrupt running tenant training jobs or inference endpoints | Equinix Metal custom CRD reconciliation, Crossplane and Cluster API provisioning, and zero-downtime monolith decomposition |
| **Release Governance** | Environment promotion policy, change risk tiers, rollback SLAs, DORA metrics | Paragon orchestration, billing and tenant APIs have very different blast radii and need tiered approval | Parallel API versions on the Equinix billing/orders portal, and OPA-gated self-service provisioning at MOH |
| **AI Observability** | Three signal layers: app metrics (OTel/Prometheus), GPU telemetry (NVIDIA DCGM), LLM metrics (TTFT, tokens/sec, KV-cache) | H100/H200 utilization is the margin driver for GPUaaS/MaaS, and per-tenant visibility feeds metering | Early Istio and distributed tracing adopter (Zipkin, Fluentd, Kafka) and a zero-code-change common logging framework |
| **Zero-Trust Security** | Workload identity (SPIFFE/SPIRE), mTLS everywhere, secrets and keys in Vault/KMS, policy as code | Sovereign AI tenants need cryptographic isolation and no implicit trust between namespaces or tenants | SPIFFE/SPIRE with IRSA/Pod Identity on the MOH zero-trust EKS platform on GCC CStack |
| **Compliance & Audit** | Controls mapped to evidence, immutable audit trails, continuous control validation | PDPA, ISO 27001 and IM8 shape data residency, retention and access logging | Validated against 20+ IM8 controls and caught audit-failing control-mapping errors |
| **SRE & Incident Command** | SLOs and error budgets, blameless RCA, GameDays, single incident commander | Paying GPU tenants expect credible availability and capacity SLAs | Owned Equinix billing/orders APIs at a 99.5% SLO and raised availability from 98% to 99.8% |

## Architecture & System Diagrams

```mermaid
flowchart LR
    DEV["Developer PR"] --> CI["CI Pipeline"]
    CI --> QG["Quality Gates (unit, contract, coverage)"]
    QG --> SG["Security Gates (SAST, SCA, image scan, SBOM)"]
    SG --> REG["Signed Artifact Registry"]
    REG --> GIT["GitOps Config Repo"]
    GIT --> ARGO["ArgoCD Sync"]
    ARGO --> STG["Staging Cluster"]
    STG --> POL["OPA Policy and Release Approval"]
    POL --> CAN["Canary 5 percent"]
    CAN --> AN{"Analysis: SLO and error budget OK?"}
    AN -->|"pass"| FULL["Full Rollout 100 percent"]
    AN -->|"fail"| RB["Auto Rollback"]
    RB --> GIT
```
*Every change flows through signed artifacts and a GitOps repo, so ArgoCD is the only actor touching clusters. Canary analysis against SLO metrics decides between promotion and automatic rollback.*

```mermaid
flowchart TD
    subgraph WL["Tenant Workloads"]
        APP["Paragon and Tenant Services"]
        LLM["vLLM or Triton Inference"]
        GPU["H100 or H200 Nodes"]
    end
    subgraph ID["Zero-Trust Identity"]
        SPIRE["SPIRE Server and Agents"]
        MTLS["mTLS Between Workloads"]
        VAULT["Vault and KMS Secrets"]
    end
    subgraph OBS["Observability Plane"]
        OTEL["OTel Collector"]
        DCGM["DCGM Exporter"]
        PROM["Prometheus"]
        TRACE["Trace and Log Backend"]
        GRAF["Grafana Dashboards"]
        ALERT["Alertmanager SLO Burn Alerts"]
    end
    AUD["Immutable Audit Log"]
    APP -->|"SVID issued"| SPIRE
    SPIRE --> MTLS
    MTLS --> LLM
    VAULT -->|"short-lived secrets"| APP
    LLM -->|"TTFT and tokens per sec"| OTEL
    APP -->|"traces and metrics"| OTEL
    GPU --> DCGM
    DCGM -->|"util, memory, power, XID"| PROM
    OTEL --> PROM
    OTEL --> TRACE
    PROM --> GRAF
    PROM --> ALERT
    MTLS -->|"access decisions"| AUD
    VAULT -->|"secret access events"| AUD
```
*Workload identity from SPIRE secures every hop with mTLS while OTel and DCGM feed one Prometheus-centred observability plane. Audit events from the identity and secrets layers land in an immutable store for ISO 27001, PDPA and IM8 evidence.*

## Associate Director Interview Q&As

### Q7.1: How would you design CI/CD and GitOps for a multi-tenant GPU private cloud platform with many squads?
- **Executive Answer (30-Second Pitch):** I would standardize on a GitOps model where Git is the source of truth and ArgoCD reconciles every cluster, fronted by a shared pipeline template that every squad inherits. Quality and security gates are enforced in the platform pipeline, not left to each team, and golden-path templates make the compliant route the easiest one.
- **Architectural Breakdown & Trade-Offs:**
  - Separate app repos from a config repo (app-of-apps or ApplicationSets per cluster and environment) so promotion is a Git change that is auditable and reversible.
  - Pipeline gates: unit and contract tests, SAST, dependency and container image scanning, SBOM and image signing, with admission control verifying signatures at deploy time.
  - Pull-based ArgoCD keeps cluster credentials out of CI and gives drift detection, at the cost of a learning curve and slower feedback than push deploys.
  - Shared pipeline templates give consistency but reduce squad autonomy, so allow documented escape hatches reviewed by the platform team.
- **Associate Director Lens:** I would measure adoption and DORA metrics (lead time, deploy frequency, change failure rate, MTTR) per squad and run the pipeline as a product with its own roadmap, rather than mandating it by decree.
- **Vinod's Proof Point:** At Equinix Metal I built reconciliation-driven provisioning with a custom CRD for API gateway provisioning, Cluster API and Crossplane, so declarative desired state is a pattern I have run in production. At MOH I led delivery of a Backstage IDP with OPA-gated self-service provisioning.
- **Follow-Up Trap:** **Probing Q:** Does GitOps slow down emergency fixes? - **Counter:** No, a hotfix is still a Git commit with an expedited approval path, and the audit trail it leaves is exactly what you want during an incident.

### Q7.2: How do you implement progressive delivery (canary and blue-green) safely for platform services that tenants depend on?
- **Executive Answer (30-Second Pitch):** I use canary releases with automated analysis for stateless control-plane and API services, and blue-green for changes that need an instant switch-back such as schema-coupled components. Promotion is decided by SLO metrics and not by human intuition, and anything touching running GPU jobs gets extra caution.
- **Architectural Breakdown & Trade-Offs:**
  - Argo Rollouts or a service mesh splits traffic in steps (for example 5, 25, 50, 100 percent) with analysis templates querying Prometheus for error rate, latency and saturation.
  - Blue-green costs double capacity, which is expensive on scarce GPU nodes, so reserve it for CPU-side services and use canary or rolling upgrades for GPU-adjacent components.
  - Database and event schema changes use expand-and-contract so old and new versions can run side by side during the rollout.
  - Node-level changes such as GPU driver or operator upgrades roll through cordon and drain by node pool, with running tenant jobs protected by disruption budgets and maintenance windows.
- **Associate Director Lens:** I would set a clear promotion policy per service tier, make rollback automatic and owned by the team, and track change failure rate so I can see whether the gates actually work.
- **Vinod's Proof Point:** At Equinix I decomposed a live monolith at 50,000 calls per second using strangler fig and Kafka decoupling, raising availability from 98 to 99.8 percent with zero downtime, and I ran parallel API versions on the billing/orders portal.
- **Follow-Up Trap:** **Probing Q:** What if the canary sees too little traffic to be statistically meaningful? - **Counter:** Use synthetic probes and shadow traffic, lengthen the analysis window, and combine technical metrics with business metrics such as successful provisioning rate.

### Q7.3: How do you govern releases across squads, including environment promotion, change risk and rollback policy?
- **Executive Answer (30-Second Pitch):** I tier services by blast radius and attach release policy to the tier, so billing and tenant-isolation components get stricter gates than internal tooling. Policy is expressed as code and enforced by the pipeline, so governance scales without a central change board becoming a bottleneck.
- **Architectural Breakdown & Trade-Offs:**
  - Risk tiers (for example Tier 0 metering/billing and identity, Tier 1 tenant-facing APIs, Tier 2 internal tools) drive required tests, approvals, canary duration and freeze windows.
  - OPA or admission policies block unsigned images, missing owners, absent resource limits and non-compliant namespaces before they reach any cluster.
  - Standard changes are pre-approved by automation, while high-risk changes need peer review plus an explicit rollback plan, balancing speed against ISO 27001 change management expectations.
  - Feature flags decouple deploy from release, allowing dark launches but adding flag debt that needs expiry rules.
- **Associate Director Lens:** I would run a lightweight release council only for Tier 0 changes, publish the policy as an ADR, and review change failure and rollback metrics monthly with squad leads.
- **Vinod's Proof Point:** At MOH I built governance as a product, with OPA-gated self-service provisioning in Backstage and a tiered common-code library for auth, encryption SDK and audit logging. At Equinix I was an Architecture Review Board member.
- **Follow-Up Trap:** **Probing Q:** Won't tiered gates frustrate fast-moving squads? - **Counter:** Only if the gates are slow or manual, so I invest in automation and fast feedback and let low-risk tiers ship many times a day.

### Q7.4: What does a full-stack observability design look like for an AI platform covering application, GPU and LLM layers?
- **Executive Answer (30-Second Pitch):** I design three correlated signal layers: application metrics and traces through OpenTelemetry and Prometheus, GPU hardware telemetry through NVIDIA DCGM, and LLM-specific serving metrics such as TTFT, tokens per second and KV-cache usage. The value comes from correlating them per tenant and per workload, so we can explain both an outage and a margin problem.
- **Architectural Breakdown & Trade-Offs:**
  - App layer: OTel SDKs and collectors emit RED metrics, traces and structured logs with tenant and request IDs, and Prometheus handles metrics with long-term storage for capacity trends.
  - GPU layer: DCGM exporter gives utilization, memory, power, temperature, NVLink and XID errors, which feed both health alerting and utilization-based cost reporting.
  - LLM layer: vLLM or Triton expose time to first token, inter-token latency, tokens per second, queue depth, batch size and KV-cache hit and occupancy, which map directly to inference SLOs.
  - Cardinality is the main trade-off, so label by tenant and model but not by request, sample traces (tail-based for errors), and set retention tiers to control storage cost.
- **Associate Director Lens:** I would define a shared telemetry standard and dashboards-as-code so every squad emits the same labels, and I would tie GPU utilization and latency SLOs to product KPIs reviewed with Product and Finance.
- **Vinod's Proof Point:** At Equinix I was an early adopter of Istio with distributed tracing (Zipkin, Fluentd, Kafka) and built a zero-code-change common logging framework across Java, Scala, Node.js and Python. GPU and LLM metrics are an adjacent extension of that discipline, and I would say so plainly.
- **Follow-Up Trap:** **Probing Q:** GPU utilization shows 90 percent but tenants complain of slow inference, why? - **Counter:** Utilization only says the SMs are busy, so check queueing, batch sizing, KV-cache pressure, memory bandwidth and noisy neighbours on shared GPUs before blaming capacity.

### Q7.5: How would you build a zero-trust security model with SPIFFE/SPIRE, mTLS and Vault/KMS for a sovereign multi-tenant AI cloud?
- **Executive Answer (30-Second Pitch):** Every workload gets a cryptographic identity from SPIRE and every call is mutually authenticated over mTLS, so network location grants no trust. Secrets and keys live in Vault and KMS with short-lived credentials, and authorization is policy as code, giving tenant isolation that we can prove to auditors.
- **Architectural Breakdown & Trade-Offs:**
  - SPIRE issues short-lived SVIDs attested by node and workload selectors, and a mesh or sidecar-less library terminates mTLS, with automatic rotation removing long-lived certificate toil.
  - Vault or KMS provides dynamic secrets, envelope encryption and per-tenant keys, with customer-managed keys as an option for sovereign AI customers.
  - Default-deny network policies plus OPA authorization enforce namespace and tenant boundaries, while GPU-sharing modes such as MIG give stronger isolation than time-slicing.
  - Costs include mesh latency and operational complexity, and SPIRE becomes a Tier 0 dependency that needs HA and a tested failure mode.
- **Associate Director Lens:** I would make identity and secrets a platform capability with a named owning squad, a published threat model, and quarterly reviews with the security team rather than leaving it to each service team.
- **Vinod's Proof Point:** At MOH I was sole architecture authority for a zero-trust EKS platform on GCC CStack serving 25+ government apps, using SPIFFE/SPIRE with IRSA and Pod Identity, VPC Lattice and three classification-isolated namespaces.
- **Follow-Up Trap:** **Probing Q:** What happens if the SPIRE server is down? - **Counter:** Agents cache SVIDs and bundles so existing workloads keep running until expiry, which is why we run SPIRE HA, tune SVID TTLs and alert on issuance failures.

### Q7.6: How do you meet ISO 27001, PDPA and IM8 requirements with audit trails in a private AI cloud?
- **Executive Answer (30-Second Pitch):** I treat compliance as continuous evidence generation rather than an annual scramble: controls are mapped to technical enforcement points, and audit trails are produced by the platform automatically. That gives auditors proof and gives engineers guardrails instead of paperwork.
- **Architectural Breakdown & Trade-Offs:**
  - Build a control-to-evidence matrix: each ISO 27001 Annex A, IM8 and PDPA obligation maps to a policy, a technical control and a log or report that proves it.
  - Audit logging covers API access, secret reads, admin actions, model and data access, shipped to an immutable append-only store with retention aligned to policy.
  - PDPA drives data residency, purpose limitation, consent and deletion handling, so tenant data and model artifacts stay in-region with encryption and access reviews.
  - Continuous checks (policy as code, config drift detection) cost engineering effort but reduce audit findings, and logs must avoid capturing personal data in prompts.
- **Associate Director Lens:** I would assign control owners per squad, run quarterly internal audits, and keep a single compliance backlog so security findings compete transparently with feature work.
- **Vinod's Proof Point:** At MOH I validated the platform against 20+ IM8 controls and caught audit-failing control-mapping errors before they became findings, and I delivered a common-code library including audit logging and encryption SDK.
- **Follow-Up Trap:** **Probing Q:** How do you handle LLM prompts and outputs that may contain personal data under PDPA? - **Counter:** Minimize and mask at ingress, set short retention with tenant-controlled opt-in for logging, encrypt at rest, and keep audit metadata separate from payloads.

### Q7.7: How do you set SLOs and error budgets for platform services and use them to steer delivery decisions?
- **Executive Answer (30-Second Pitch):** I pick a few user-visible SLIs per service, set SLOs with the business, and use the error budget as the shared currency between feature velocity and reliability. When the budget is burning, we slow releases and invest in reliability, and when it is healthy, we ship faster.
- **Architectural Breakdown & Trade-Offs:**
  - Example SLIs: API availability and latency for provisioning, GPU job start time, inference TTFT percentile, and metering pipeline completeness and freshness.
  - Use multi-window burn-rate alerts so pages indicate real budget risk, and avoid alerting on raw CPU or on every GPU blip.
  - Over-tight SLOs are costly because redundancy on H100 or H200 capacity is expensive, so SLO tiers should align to pricing tiers and customer contracts.
  - An error-budget policy defines consequences, such as freezing non-critical releases, and needs executive sign-off to be credible.
- **Associate Director Lens:** I would review SLO attainment monthly with Product and customer-facing teams, and use budget data to justify reliability investment rather than arguing from opinion.
- **Vinod's Proof Point:** At Equinix I owned the billing/orders portal APIs, serving millions of requests per day with a 99.5% SLO and parallel API versions, and the monolith decomposition lifted availability from 98 to 99.8 percent.
- **Follow-Up Trap:** **Probing Q:** Product wants to release during a budget freeze, what do you do? - **Counter:** Escalate with the data, offer a risk-reduced path such as flags or a smaller canary, and make the exception explicit and recorded rather than silently bypassing the policy.

### Q7.8: Walk me through how you would run incident management and blameless RCA for a platform serving paying GPU tenants.
- **Executive Answer (30-Second Pitch):** I use a clear incident command structure with severity levels, one incident commander, a communications lead and a scribe, then a blameless postmortem focused on systemic causes. Action items are tracked to closure, because an RCA that does not change the system is just a document.
- **Architectural Breakdown & Trade-Offs:**
  - Severity matrix tied to tenant impact (for example GPU capacity loss, inference outage, billing inaccuracy), with defined paging, status page and customer communication rules.
  - Runbooks and automated diagnostics reduce MTTR, and on-call rotations must be sustainable, with follow-the-sun or secondary escalation where needed.
  - Blameless RCA uses a timeline, contributing factors and detection gaps rather than a single root cause, and avoids naming individuals.
  - Heavy process slows small incidents, so lightweight templates for low severity and full command for Sev1 keep overhead proportional.
- **Associate Director Lens:** I would review incident trends across squads, ensure action items have owners and deadlines, and report MTTR, repeat-incident rate and action closure rate to leadership.
- **Vinod's Proof Point:** At Equinix I built the org-wide multi-tenant Kafka event bus with schema compatibility checks and lag monitoring, eliminating a class of cross-team incidents. I also directed a 2023 LLaMA-based agentic AI pilot for SRE operations.
- **Follow-Up Trap:** **Probing Q:** The same incident type keeps recurring, what is wrong? - **Counter:** Postmortem actions are probably not being prioritized or are too tactical, so I fix the governance by putting reliability actions on the roadmap with owners and checking closure.

### Q7.9: How do you use GameDays and chaos testing to prove reliability, and how do you keep lower environments stable and representative?
- **Executive Answer (30-Second Pitch):** I run scheduled GameDays that inject realistic failures such as node loss, GPU XID errors, SPIRE or Kafka outage and region impairment, to verify runbooks, alerts and failover before customers find the gaps. Stable, production-like lower environments make that safe and make release gates trustworthy.
- **Architectural Breakdown & Trade-Offs:**
  - Start in staging with a small blast radius and hypothesis-driven experiments, graduate to production-limited tests once abort conditions and rollback are rehearsed.
  - Scenarios for RE:AI include GPU node failure during a training job, DCGM alert storms, metering pipeline lag, and certificate rotation failure.
  - Lower environments need environment parity via the same GitOps manifests, ephemeral per-PR namespaces, synthetic data without personal data, and quotas to stop test jobs starving shared GPUs.
  - Full GPU parity is costly, so use a small real-GPU pool plus MIG slices or simulated GPU metrics for most tests, and reserve full-scale load tests for scheduled windows.
- **Associate Director Lens:** I would assign a named owner for environment health, publish environment SLAs, and make GameDay findings feed the shared reliability backlog and quarterly planning.
- **Vinod's Proof Point:** At Equinix I used GitOps-style reconciliation for cluster provisioning and built a billing-path ingestion pipeline with no-data-loss and ordering guarantees. At Juniper I built a private cloud test platform on OpenStack, which is directly relevant to test environment design.
- **Follow-Up Trap:** **Probing Q:** Isn't chaos testing in production reckless? - **Counter:** It is reckless without guardrails, so we require a hypothesis, abort criteria, limited blast radius, off-peak timing and stakeholder sign-off, and we start in staging.

### Q7.10: How would you bring observability, security and SRE together into one operating model across multiple squads in your first 90 days?
- **Executive Answer (30-Second Pitch):** I would baseline the current state, define a small set of Tier 0 services with SLOs, a common telemetry and identity standard, and a single release and incident process. Then I would deliver quick wins such as a shared GPU and LLM dashboard and signed-image enforcement, and expand through team leads.
- **Architectural Breakdown & Trade-Offs:**
  - Days 0-30: assess pipelines, alerts, audit evidence and incident history, and identify the top reliability and compliance gaps with squad leads.
  - Days 30-60: roll out the OTel and DCGM standard, SPIFFE identity for Tier 0 services, and error-budget policy for metering and provisioning.
  - Days 60-90: run the first GameDay, publish control-to-evidence mapping, and instrument DORA and SLO dashboards for leadership.
  - Trade-off is breadth versus depth, so I prioritize by tenant impact and revenue risk, and defer low-risk services to a later wave.
- **Associate Director Lens:** I would work through team leads, use ADRs and a platform reliability council for decisions, and align Product, Infra/DC Ops and Security on shared priorities and metrics.
- **Vinod's Proof Point:** At MOH I led a 5-10 engineer core platform team and delivered zero-trust, IM8 validation and a Backstage IDP together, and at Equinix I led teams of up to 15 engineers with observability and IDP delivery.
- **Follow-Up Trap:** **Probing Q:** Squads resist new standards, how do you drive adoption? - **Counter:** Provide golden-path templates that make the standard the cheapest option, show wins with data, and reserve hard enforcement for Tier 0 and compliance-critical controls.
