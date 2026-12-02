---
id: module-08
number: "08"
title: "Associate Director Leadership, Multi-Team Delivery & STAR Stories"
short_title: "AD Leadership & STAR"
badge: "Executive Track"
read_time: "22 min"
description: "Leading through Team Leads, ARB/RFC governance, matrixed stakeholder alignment, delivery risk & tech debt, plus 8 ready-to-use STAR stories from Vinod's CV."
---

## Executive Summary

An Associate Director of Product Engineering at Singtel RE:AI is judged on leverage: how many squads ship reliably because of the operating model you built, not how many tickets you personally closed. RE:AI runs a multi-tenant GPU/AI private cloud (H100/H200, GPUaaS/MaaS/TaaS/IaaS, Paragon orchestration) where metering accuracy, tenant isolation, and sovereign compliance (PDPA, ISO 27001, IM8) are non-negotiable, so leadership must be wired into governance and SLOs.

| Pillar | RE:AI Expectation | Vinod's Track Record |
| :--- | :--- | :--- |
| **Leading via Team Leads** | Scale through leads with clear ownership, skip-levels, coaching, and outcome-based delegation across platform, billing, and AI squads. | Led teams of up to 15 engineers at Equinix and a 5-10 engineer core platform team at MOH NAD; directed the 2023 LLaMA-based agentic SRE pilot. |
| **Architectural Governance** | Lightweight RFC/ADR/ARB that standardizes the paved road (identity, tenancy, metering) without blocking squads. | Architecture Review Board member; sole architecture authority for the MOH zero-trust EKS platform; Backstage IDP with OPA-gated self-service and a tiered common-code library. |
| **Matrixed Stakeholders** | Align Product, Infra/DC, Security/Compliance, and Sales/Solutions on roadmap, capacity, and customer commitments. | Served 25+ government apps at MOH with 3 classification-isolated namespaces; validated against 20+ IM8 controls and caught audit-failing control-mapping errors. |
| **Delivery & Capacity** | Predictable milestones, explicit tech-debt budget, incident command with blameless learning, and GPU capacity treated as a scarce shared resource. | Decomposed a live monolith at 50,000 calls/sec with zero downtime (98% to 99.8% availability); owned billing/orders APIs at a 99.5% SLO; built a device-farm scheduler with reservation queues, priority, and timeout release. |

> [!NOTE]
> Honest framing: Vinod's hands-on Java peak was Java 5. His AD pitch rests on architecture, governance, and multi-team delivery, and he positions modern Java depth as something his Team Leads own and he reviews through ADRs and design reviews.

## Multi-Team Operating Model Diagram

```mermaid
flowchart TD
    AD["Associate Director, Product Engineering"]
    ARB["Architecture Review Board (RFC and ADR gate)"]
    TL1["Team Lead: Platform and Provisioning"]
    TL2["Team Lead: Metering, Billing and APIs"]
    TL3["Team Lead: AI Services (MaaS and TaaS)"]
    SQ1["Squads: bare-metal, K8s, GPU scheduling"]
    SQ2["Squads: Kafka events, usage ledger, invoices"]
    SQ3["Squads: model serving, MLOps, agents"]
    PROD["Product and Sales"]
    INFRA["Infra and Data Centre Ops"]
    SEC["Security and Compliance (PDPA, ISO 27001, IM8)"]
    DORA["Delivery and SLO Dashboard (DORA, error budgets)"]
    AD --> TL1
    AD --> TL2
    AD --> TL3
    TL1 --> SQ1
    TL2 --> SQ2
    TL3 --> SQ3
    AD --> ARB
    ARB -.->|"paved road standards"| SQ1
    ARB -.->|"paved road standards"| SQ2
    ARB -.->|"paved road standards"| SQ3
    PROD -->|"roadmap and commitments"| AD
    INFRA -->|"GPU capacity and lead times"| AD
    SEC -->|"control requirements"| ARB
    SQ1 --> DORA
    SQ2 --> DORA
    SQ3 --> DORA
    DORA -->|"risk and scope signals"| AD
```
*The AD leads through three Team Leads while the ARB sets paved-road standards. Product, Infra, and Security feed the AD and ARB, and a shared SLO and DORA dashboard closes the loop.*

## Leadership & Governance Q&As

### Q8.1: How do you lead multiple squads through Team Leads without micromanaging or becoming a bottleneck?
- **Executive Answer (30-Second Pitch):** I delegate outcomes rather than tasks. Each lead owns a charter, an SLO, and a decision boundary, and I inspect through dashboards, written RFCs, and skip-level conversations rather than status meetings. I stay out of the path of daily decisions and step in only on irreversible or cross-team choices.
- **Architectural Breakdown & Trade-Offs:**
  - Decision rights matrix: one-way-door decisions (tenancy model, metering schema, identity) escalate to the ARB; two-way-door decisions stay with the lead.
  - Outcome contracts per lead: SLO, delivery predictability, and cost/utilization targets, reviewed on a fixed cadence.
  - Skip-levels and design-review attendance give signal without overriding the lead; the trade-off is slower early visibility versus higher lead ownership.
  - Written weekly lead updates (risks, asks, decisions) replace status meetings and create an audit trail.
- **Associate Director Lens:** The test is whether a squad can ship correctly while I am on leave. If every decision needs me, I have built a hierarchy rather than a platform organization.
- **Vinod's Proof Point:** Led teams of up to 15 engineers at Equinix and a 5-10 engineer core platform team at MOH NAD, and served on an Architecture Review Board.
- **Follow-Up Trap:** **Probing Q:** What do you do when a lead keeps missing commitments? - **Counter:** Diagnose first (clarity, capacity, skill, or will), give explicit written expectations and coaching, then adjust scope or role if the pattern persists, without silently taking the work back.

### Q8.2: You are not hands-on daily. How do you keep a credible technical pulse across GPU, Kafka, and Kubernetes platforms?
- **Executive Answer (30-Second Pitch):** I keep a pulse through design reviews, incident reviews, and architecture reading rather than coding on the critical path. I ask first-principles questions that expose gaps in failure modes, capacity, and isolation, and I validate by reading RFCs and dashboards myself.
- **Architectural Breakdown & Trade-Offs:**
  - Review every RFC and ADR for failure modes, blast radius, tenant isolation, and metering correctness.
  - Attend post-incident reviews and sample production dashboards (latency, error budget, GPU utilization, consumer lag).
  - Use small, time-boxed proof-of-concept work or architecture spikes to stay calibrated, never as owner of a deliverable.
  - Trade-off: depth in one stack versus breadth across stacks; I go deep on platform patterns and rely on leads for implementation specifics such as modern Java and Spring.
- **Associate Director Lens:** Credibility comes from asking questions the leads respect, and from admitting where a lead knows more than I do.
- **Vinod's Proof Point:** At MOH NAD he was the sole architecture authority for a zero-trust EKS platform, and earlier directed the 2023 LLaMA-based agentic AI pilot for SRE operations at Equinix.
- **Follow-Up Trap:** **Probing Q:** Would you pass a deep Java 21 code review? - **Counter:** My hands-on Java peak was Java 5. I own the architecture, SLO, and review standards, and I pair that with strong leads who own language-level decisions.

### Q8.3: How do you balance squad autonomy with standardization using RFCs, ADRs, and an Architecture Review Board?
- **Executive Answer (30-Second Pitch):** Standardize the expensive-to-change things (identity, tenancy, event schemas, metering, observability) and leave the rest to squads. The ARB is a lightweight consultative gate with a time-boxed review SLA, and the paved road must be easier than going off-road.
- **Architectural Breakdown & Trade-Offs:**
  - Tiering: Tier 1 changes (tenant isolation, billing data model, identity) need ARB approval; Tier 2 needs an ADR and lead sign-off; Tier 3 is free.
  - RFC template: problem, options, trade-offs, rollout and rollback, security and compliance impact, cost impact.
  - Governance as a product: self-service templates with policy-as-code (OPA) so compliance is enforced by default rather than by meetings.
  - Trade-off: strong standards reduce incidents and audit effort but can slow experimentation, so keep a documented exception path with expiry dates.
- **Associate Director Lens:** Measure the ARB by lead time added and incidents avoided; a gate nobody can pass quickly gets bypassed.
- **Vinod's Proof Point:** Architecture Review Board member; built a Backstage IDP with OPA-gated self-service provisioning and a tiered common-code library (auth, encryption SDK, audit logging) at MOH NAD.
- **Follow-Up Trap:** **Probing Q:** A squad bypasses the ARB to hit a launch date. What now? - **Counter:** Assess risk first, accept or mitigate with a time-bound exception, then fix the root cause (review latency or unclear tiering) instead of punishing the squad.

### Q8.4: How do you resolve conflicts between Product, Infra, Security, and Sales in a matrixed organization?
- **Executive Answer (30-Second Pitch):** I turn opinions into explicit trade-offs with data and a named decision owner. Each party gets heard in a structured forum, and I bring options priced in time, risk, cost, and customer impact, then escalate only when the decision is above my authority.
- **Architectural Breakdown & Trade-Offs:**
  - Typical conflicts: Sales promises a GPU tenant date, Infra has hardware lead-time limits, Security requires isolation controls, Product wants new features.
  - Use a single prioritized roadmap with a visible capacity model so every request shows what it displaces.
  - Security and compliance are built in as non-negotiable requirements (PDPA, ISO 27001, IM8) but negotiated on implementation approach.
  - Trade-off: a firm no protects the platform, whereas a flexible yes with phased delivery protects the customer relationship; phasing is usually the best path.
- **Associate Director Lens:** Own the narrative upward and sideways; commitments to customers go through one gate so engineering is never surprised.
- **Vinod's Proof Point:** At MOH NAD he served as the architecture authority for 25+ government apps, validated the platform against 20+ IM8 controls, and caught control-mapping errors that would have failed audit.
- **Follow-Up Trap:** **Probing Q:** Sales has already promised a date engineering cannot meet. What do you do? - **Counter:** Re-baseline with facts, offer a phased or reduced-scope delivery, align the customer message with Sales, and add a pre-commit engineering check to prevent a repeat.

### Q8.5: A key milestone is slipping. How do you detect it early and negotiate scope without losing trust?
- **Executive Answer (30-Second Pitch):** I detect slippage through leading indicators (RFC delays, unresolved dependencies, rising rework) rather than waiting for a missed date. Then I go to stakeholders early with options: cut scope, add capacity, move the date, or reduce risk by phasing, each with explicit consequences.
- **Architectural Breakdown & Trade-Offs:**
  - Leading indicators: cycle-time trend, blocked dependencies, unresolved design questions, and test or environment instability.
  - Protect the non-negotiables (data correctness, tenant isolation, billing accuracy) and flex on breadth, polish, and secondary features.
  - Slice the milestone into a thin end-to-end path first (for example, one tenant, one GPU SKU, metered end to end) so value lands before full scope.
  - Trade-off: adding people late slows delivery; descoping early is cheaper than a rushed launch with a metering defect.
- **Associate Director Lens:** Bad news early and with options builds trust; bad news late with excuses destroys it.
- **Vinod's Proof Point:** Decomposed a live monolith at 50,000 calls/sec using strangler fig and Kafka decoupling, delivering incrementally with zero downtime rather than a big-bang cutover.
- **Follow-Up Trap:** **Probing Q:** The CEO-level stakeholder insists on the original date and full scope. - **Counter:** Present the risk register and a quantified trade-off (what breaks, who is affected), offer the phased path, and request an explicit decision from the stakeholder on the risk they accept.

### Q8.6: How do you balance technical debt against feature velocity, and justify the investment to the business?
- **Executive Answer (30-Second Pitch):** I treat debt as a managed portfolio with an explicit capacity budget, not a cleanup wish list. I tie each debt item to a business risk (incident rate, audit exposure, onboarding speed, GPU utilization) and fund it through a standing allocation plus targeted initiatives.
- **Architectural Breakdown & Trade-Offs:**
  - Maintain a debt register ranked by risk and cost-of-delay, reviewed with Product each planning cycle.
  - Reserve a fixed share of capacity for reliability and debt, adjusted by error-budget state: budget burned means debt work takes priority.
  - Prefer incremental modernization (strangler pattern, anti-corruption layers) over rewrites.
  - Trade-off: velocity today versus incident and audit cost tomorrow; DORA metrics (lead time, change failure rate, MTTR) make the case visible.
- **Associate Director Lens:** Speak to the business in risk and cost, never in aesthetics of code.
- **Vinod's Proof Point:** Raised availability from 98% to 99.8% by incrementally decomposing a live monolith, and delivered a tiered common-code library (auth, encryption SDK, audit logging) at MOH NAD to cut repeated rework across apps.
- **Follow-Up Trap:** **Probing Q:** Product says no capacity for debt this quarter. - **Counter:** Tie the item to a concrete risk or customer commitment, propose the smallest slice that retires the risk, and agree the trigger (error budget or incident count) that automatically lifts its priority.

### Q8.7: How do you hire, level, and coach Team Leads and senior engineers for a fast-growing AI platform organization?
- **Executive Answer (30-Second Pitch):** I hire for judgment and ownership first, domain depth second, and I level against clear scope-of-impact expectations. For leads I coach on delegation, written communication, and decision hygiene, with explicit growth plans and succession cover for critical roles.
- **Architectural Breakdown & Trade-Offs:**
  - Hiring loop: system design with failure-mode probing, a past-project deep dive, and a values and collaboration interview; GPU, Kafka, or K8s depth is calibrated to the role.
  - Leveling rubric: scope (squad, multi-squad, org), ambiguity handled, and influence beyond the team.
  - Coaching: 1:1s focused on growth, feedback tied to observed behavior, and rotating tech-lead responsibilities to build a bench.
  - Trade-off: hiring specialists fast versus growing generalists; a mix with strong onboarding paved-road docs keeps ramp-up short.
- **Associate Director Lens:** The leading metric of my leadership is how many leads are ready to take a bigger scope.
- **Vinod's Proof Point:** Led teams of up to 15 engineers at Equinix and a 5-10 engineer core platform team at MOH NAD, and led Internal Developer Platform delivery that raised the baseline for other engineers.
- **Follow-Up Trap:** **Probing Q:** A brilliant engineer is toxic to the team. Do you keep them? - **Counter:** Give direct feedback with clear expectations and a deadline; sustained harm to collaboration outweighs individual output, so I act if behavior does not change.

### Q8.8: A Sev-1 hits the metering or GPU-tenant platform. How do you run incident command and the blameless RCA?
- **Executive Answer (30-Second Pitch):** Stabilize first with a clear incident commander, communications lead, and technical lead, then diagnose. Afterwards run a blameless RCA that produces owned, time-bound action items focused on systemic causes, such as missing guardrails, rather than individuals.
- **Architectural Breakdown & Trade-Offs:**
  - Roles: incident commander runs the process, a technical lead drives diagnosis, and a communications lead updates tenants and executives on a fixed cadence.
  - Priority order: mitigate customer impact (rollback, failover, traffic shift), preserve data correctness (especially billing and metering), then root cause.
  - RCA: timeline, contributing factors, detection gap, and action items tracked on the same backlog with owners and dates.
  - Trade-off: fast rollback versus preserving evidence; capture diagnostics automatically before rollback.
- **Associate Director Lens:** I shield the responders, own external communication, and ensure learning reaches other squads through the ARB and shared runbooks.
- **Vinod's Proof Point:** Owned billing/orders APIs at a 99.5% SLO and built an org-wide multi-tenant Kafka event bus with schema compatibility checks and lag monitoring that eliminated a class of cross-team incidents.
- **Follow-Up Trap:** **Probing Q:** Executives demand to know who is at fault during the incident. - **Counter:** Redirect to impact, mitigation status, and ETA during the incident, and commit to a blameless review afterwards that examines the system, process, and tooling gaps.

## 8 Ready-to-Use STAR Stories

### STAR 1: Decomposing a Live Monolith at 50,000 Calls/Sec with Zero Downtime
- **Scenario / Prompt:** Tell me about a time you led a high-risk architectural transformation on a revenue-critical system.
- **S/T (Context & Stakes):** At Equinix Metal, a live monolith handled 50,000 calls/sec and ran at 98% availability, hurting customers and cross-team delivery. The task was to raise reliability without any customer-visible downtime.
- **A (AD-Level Actions):**
  - Sequenced the work with a strangler fig pattern, routing traffic slice by slice to new services with rollback at every step.
  - Decoupled hot paths and cross-service dependencies through Kafka so failures stopped cascading.
  - Aligned dependent teams and stakeholders on the migration order, ownership boundaries, and cutover criteria.
  - Defined availability targets and monitoring up front, so each cutover was judged on measured results.
- **R (Measurable Result):** Availability rose from 98% to 99.8% with zero downtime during the migration.
- **Singtel RE:AI Transferability:** The same incremental, rollback-safe approach applies to evolving Paragon-adjacent control-plane and metering services for GPUaaS tenants without interrupting live H100/H200 workloads.

### STAR 2: Building an Org-Wide Multi-Tenant Kafka Event Bus
- **Scenario / Prompt:** Describe a platform you built that multiple teams depended on and how you governed it.
- **S/T (Context & Stakes):** Teams integrated through ad hoc point-to-point interfaces, which caused repeated cross-team incidents when schemas changed or consumers fell behind.
- **A (AD-Level Actions):**
  - Designed a shared multi-tenant Kafka event bus as a platform product with clear tenant boundaries and ownership.
  - Introduced schema compatibility checks as a gate so producers could not break consumers silently.
  - Added consumer lag monitoring and alerting so teams detected problems before customers did.
  - Drove adoption by publishing standards and onboarding teams rather than mandating a big-bang migration.
- **R (Measurable Result):** The bus was adopted org-wide and eliminated a class of cross-team incidents.
- **Singtel RE:AI Transferability:** A governed event backbone is the right foundation for GPU usage events, metering, and billing across GPUaaS, MaaS, and TaaS tenants with schema evolution under control.

### STAR 3: Catching IM8 Control-Mapping Errors Before Audit
- **Scenario / Prompt:** Tell me about a time compliance or security rigor changed the outcome of a delivery.
- **S/T (Context & Stakes):** At MOH NAD, the zero-trust EKS platform on the Singapore GCC CStack serving 25+ government apps had to be validated against IM8 controls. A failed audit would block onboarding of government workloads.
- **A (AD-Level Actions):**
  - Took ownership as sole architecture authority and mapped platform controls (SPIFFE/SPIRE, IRSA/Pod Identity, namespace isolation, VPC Lattice) to IM8 requirements.
  - Ran a systematic review of the control mappings with security stakeholders rather than trusting the initial documentation.
  - Identified control-mapping errors that would have failed audit and corrected the architecture and evidence.
  - Institutionalized the mapping as a reviewed artifact so future changes were checked against controls.
- **R (Measurable Result):** The platform was validated against 20+ IM8 controls, and audit-failing control-mapping errors were caught and fixed before audit.
- **Singtel RE:AI Transferability:** Directly maps to RE:AI sovereign AI requirements: PDPA, ISO 27001, IM8, and tenant isolation evidence for regulated customers.

### STAR 4: Backstage IDP with OPA-Gated Governance-as-a-Product
- **Scenario / Prompt:** How have you scaled governance without becoming a bottleneck for engineering teams?
- **S/T (Context & Stakes):** At MOH NAD, multiple application teams needed to provision resources quickly while the platform had to enforce strict classification and security guardrails across 25+ government apps.
- **A (AD-Level Actions):**
  - Built a Backstage Internal Developer Platform as the self-service front door for provisioning.
  - Gated provisioning with OPA policy-as-code so compliance was enforced automatically at request time.
  - Created a tiered common-code library (auth, encryption SDK, audit logging) so teams inherited secure defaults.
  - Treated the platform as a product: documented paved roads and gathered feedback from application teams.
- **R (Measurable Result):** Self-service provisioning with enforced guardrails replaced manual review for standard requests, and teams reused a common secure code baseline across apps.
- **Singtel RE:AI Transferability:** A Backstage plus OPA model suits RE:AI tenant onboarding, GPU quota requests, and policy enforcement at scale with consistent audit trails.

### STAR 5: Billing/Orders APIs at 99.5% SLO and No-Data-Loss Billing Ingestion
- **Scenario / Prompt:** Tell me about owning a revenue-critical service where correctness mattered as much as availability.
- **S/T (Context & Stakes):** At Equinix Metal, the billing and orders portal APIs served millions of requests per day with parallel API versions, and billing data had to be ingested without loss or ordering errors.
- **A (AD-Level Actions):**
  - Owned the APIs against a 99.5% SLO and managed parallel API versions so customers could migrate on their own timeline.
  - Built the billing-path log ingestion pipeline with no-data-loss and ordering guarantees.
  - Set correctness expectations with the teams that produced the data, including durability and ordering requirements.
  - Used the SLO as the shared language with Product and dependent teams for prioritization decisions.
- **R (Measurable Result):** The billing and orders APIs ran to a 99.5% SLO across millions of requests per day, and the billing ingestion pipeline delivered with no data loss and preserved ordering.
- **Singtel RE:AI Transferability:** Directly applicable to GPU metering and billing accuracy for GPUaaS, MaaS, and TaaS, where usage records must be complete, ordered, and defensible.

### STAR 6: Bare-Metal and Kubernetes Provisioning Platform
- **Scenario / Prompt:** Describe a complex infrastructure platform you led across multiple layers of the stack.
- **S/T (Context & Stakes):** Equinix Metal needed reliable, self-service provisioning of bare-metal compute and Kubernetes clusters for customers and internal teams.
- **A (AD-Level Actions):**
  - Directed bare-metal compute provisioning using Tinkerbell and Nutanix.
  - Directed Kubernetes cluster provisioning with Cluster API and Crossplane for declarative lifecycle management.
  - Built a custom CRD with reconciliation logic for API gateway provisioning and supported Go Terraform providers for customer automation.
  - Organized the teams around clear interface contracts between hardware provisioning, cluster lifecycle, and API layers.
- **R (Measurable Result):** Delivered a self-service provisioning stack spanning bare-metal and Kubernetes with declarative, reconciliation-driven operation, leading teams of up to 15 engineers.
- **Singtel RE:AI Transferability:** The same layered pattern (hardware provisioning, cluster lifecycle, tenant APIs) underpins GPU cluster delivery on H100/H200 and Paragon-style orchestration.

### STAR 7: Device-Farm Scheduler as a GPU-Quota Analogue
- **Scenario / Prompt:** Tell me about a time you managed scarce shared resources across competing teams.
- **S/T (Context & Stakes):** At Juniper Networks, a limited pool of physical test devices had to be shared across many teams, and idle reservations wasted scarce hardware.
- **A (AD-Level Actions):**
  - Designed a device-farm scheduler with reservation queues so teams had predictable access.
  - Added priority allocation so urgent work could preempt in line with agreed policy.
  - Implemented timeout release to reclaim idle reservations and raise utilization.
  - Aligned the consuming teams on fairness rules before rollout so the policy was accepted rather than imposed.
- **R (Measurable Result):** Teams shared a scarce device pool through queued, prioritized reservations with automatic reclamation of idle holds, improving fairness and utilization of constrained hardware.
- **Singtel RE:AI Transferability:** Very analogous to GPU quota, fair-share scheduling, and idle reclamation in a multi-tenant H100/H200 cloud, bridging to Kueue, Slurm, and quota-based GPUaaS policies.

### STAR 8: LLaMA SRE Agentic Pilot, Zero-Code-Change Logging, and MOH MLOps/Graph RAG
- **Scenario / Prompt:** How have you introduced AI and modern observability into engineering operations responsibly?
- **S/T (Context & Stakes):** Across Equinix and MOH, operations needed better observability and AI-assisted capabilities without forcing every team to rewrite code or compromising governance.
- **A (AD-Level Actions):**
  - Directed a 2023 LLaMA-based agentic AI pilot for SRE operations, with semantic search caching.
  - Adopted Istio and distributed tracing (Zipkin, Fluentd, Kafka) early, and delivered a zero-code-change common logging framework across Java, Scala, Node.js, and Python.
  - At MOH, architected MLOps with shadow deployments so new models were validated against live traffic before promotion.
  - Architected Graph RAG and an HA analytics platform (Glue, Kinesis, Spark, Databricks) under strict governance constraints.
- **R (Measurable Result):** Delivered a working agentic SRE pilot, unified logging across four languages with no application code changes, and governed MLOps and Graph RAG capabilities on a zero-trust government platform.
- **Singtel RE:AI Transferability:** Maps to MaaS and TaaS operations: shadow-deployed model rollouts, cross-language observability for tenant workloads, and AI-assisted SRE for GPU fleet operations.
