---
id: module-09
number: "09"
title: "Rapid-Fire Cheat Sheet & Strategic Panel Questions"
short_title: "Cheat Sheet & Panel Qs"
badge: "10-Min Revision"
read_time: "10 min"
description: "1-page Java 5->21 bridge table, 1-page Spring Boot + Kafka + K8s GPU cheat table, key metrics/proof points, and high-signal questions to ask Singtel RE:AI interviewers."
---

## Executive Summary

- **Confidence checklist (read this 10 minutes before the panel):**
  - I can explain Java 8, 11, 17 and 21 by architectural impact (throughput, footprint, safety, concurrency) and not by syntax.
  - I can name the GPU sharing options (MIG, time-slicing, MPS) and say when each is acceptable for a multi-tenant sovereign cloud.
  - I can tie every platform claim to a real proof point: Equinix Metal, Kafka billing path, MOH NAD zero-trust EKS.
  - I can frame metering and billing accuracy as an event-sourcing and reconciliation problem, as I did for Equinix billing and orders APIs.
  - I can describe how I govern several squads through Team Leads: RFC and ADR gates, SLOs, DORA metrics and incident command.
  - I am honest about the bridge areas: hands-on Java peaked at Java 5 and GPU internals are adjacent. I then show the adjacent proof.
- **30-second positioning pitch:**
  - "I have 18 years building distributed platforms: bare-metal and private cloud at Equinix Metal, and a zero-trust Kubernetes platform on Singapore GCC for 25+ government apps at MOH."
  - "At Equinix I led up to 15 engineers, decomposed a live monolith at 50,000 calls/sec from 98% to 99.8% availability with zero downtime, and built the Kafka bus and billing-path pipelines with no-data-loss and ordering guarantees."
  - "That maps directly to RE:AI: a multi-tenant GPU private cloud needs provisioning, tenant isolation, scheduler fairness and trustworthy metering, with sovereign compliance (IM8, PDPA, ISO 27001) built in."
  - "I scale through Team Leads with ADR and RFC governance, and I stay credible by reading the architecture, not by writing every line."
- **Three themes to repeat:** utilization and cost per GPU-hour, metering accuracy equals revenue trust, governance as a product (paved roads, not tickets).

## 1-Page Java 5 → 21+ Architectural Bridge Table

| Version | Feature | Java 5 mental model | Production trade-off | AD soundbite |
| :--- | :--- | :--- | :--- | :--- |
| 8 | Lambdas and Streams | Anonymous inner classes plus for-loops over collections | Readable pipelines, but parallel streams share the common ForkJoinPool and can starve request threads | "I set standards for when streams are fine and ban parallel streams on request paths." |
| 8 | CompletableFuture | ExecutorService plus Future.get() blocking | Composable async, but exception handling and thread-pool sizing get subtle, and tracing context is lost across threads | "Async only where it buys throughput, with propagated trace context and bounded pools." |
| 8 | Optional and java.time | Null checks and Date/Calendar | Fewer NPEs and thread-safe time, but Optional is not for fields or DTOs | "Billing timestamps are UTC Instant everywhere, a metering-accuracy rule." |
| 11 | Container-aware JVM and HTTP client | Hand-tuned -Xmx on fixed servers | Heap defaults follow cgroup limits, so set MaxRAMPercentage and leave headroom for off-heap or OOMKilled pods | "Most Kubernetes OOMKills are memory-sizing governance gaps, not code bugs." |
| 11 | LTS baseline and G1 default | Parallel/CMS collectors tuned by hand | G1 balances pause and throughput, with less tuning but more footprint | "Pick LTS, patch quarterly, and track CVEs against ISO 27001 controls." |
| 17 | Records and sealed classes | Hand-written immutable value objects with equals/hashCode | Cheap immutable DTOs and closed hierarchies, but records are not JPA entities | "Records for event and API contracts, which suits schema-governed Kafka messages." |
| 17 | Pattern matching, text blocks, strong encapsulation | instanceof plus cast, string concatenation, reflection hacks | Cleaner code, but strong encapsulation breaks old libraries and agents on upgrade | "Upgrade cadence is a platform product with a compatibility matrix." |
| 17 | ZGC and G1 improvements | Stop-the-world pauses tuned per app | Low-pause GC for latency-sensitive inference gateways, at some CPU and memory cost | "GC choice follows the SLO: p99 latency for gateways, throughput for batch." |
| 21 | Virtual threads (Loom) | Thread-per-request on a servlet container, then NIO or reactive to scale | Simple blocking code scales to many connections, but pinning (synchronized, native calls) and unbounded downstream calls remain risks | "Loom gives reactive-level concurrency with servlet-style code, and I still bound it with semaphores and bulkheads." |
| 21 | Sequenced collections, pattern switch, structured concurrency (preview) | Manual ordering and nested if/else | Modest ergonomic gains, with preview APIs not to be used in production | "I adopt GA features and pilot previews behind flags only." |
| 21 | Generational ZGC | Tuning heap generations by hand | Better throughput than single-generation ZGC for streaming and gateway services | "Measure with real load before changing the fleet default." |

## 1-Page Spring Boot + Kafka + K8s GPU Cheat Table

| Area | Key concept | One-line architecture rule | Trade-off or failure mode | RE:AI tie-in |
| :--- | :--- | :--- | :--- | :--- |
| Spring Boot 3.x | Java 17 baseline, Jakarta namespace, auto-configuration | Starters and sensible defaults, with explicit overrides reviewed in ADRs | Upgrade pain from javax to jakarta, and hidden auto-config surprises | Standard service template via the IDP |
| Spring Boot 3.x | Actuator, probes, graceful shutdown | Separate liveness and readiness, drain on SIGTERM | Readiness tied to a flaky dependency causes cascading restarts | Safe rolling deploys of control-plane APIs |
| Spring Boot 3.x | Micrometer and OpenTelemetry | One telemetry standard with trace IDs through every hop | High-cardinality tags blow up metrics cost | Tenant-aware SLO dashboards |
| Spring Boot 3.x | Spring Security, OAuth2, Resilience4j, Data JPA | Resource server with JWT, timeouts and bulkheads, watch N+1 queries | Retries without budgets cause retry storms | Tenant APIs for GPUaaS and MaaS |
| Kafka | Partitioning, keys, ordering | Key by tenant or resource ID so per-entity order holds | Hot partitions and rebalance storms | Per-tenant usage event streams |
| Kafka | Durability: acks=all, idempotent producer, min.insync.replicas | Never lose a billable event | Latency cost and reduced availability under broker loss | Metering and billing accuracy |
| Kafka | Schema registry, compatibility, DLQ, consumer lag | Backward-compatible evolution enforced in CI, lag alerts as SLOs | Poison messages and silent lag blind spots | Usage records feeding invoices |
| K8s GPU | NVIDIA GPU Operator, device plugin, DCGM exporter | Operator manages driver, toolkit and telemetry as one lifecycle | Driver and kernel drift across nodes | H100 and H200 fleet baseline |
| K8s GPU | MIG | Hardware partition with memory and fault isolation | Fixed profiles cause fragmentation and need reconfiguration | Strong multi-tenant isolation tier |
| K8s GPU | Time-slicing | Software oversubscription with no memory isolation | Noisy neighbour and OOM risk | Dev and notebook tiers only |
| K8s GPU | MPS | Concurrent kernels from cooperating processes | Weaker fault isolation than MIG | Same-tenant inference packing |
| K8s GPU | Kueue, quotas, preemption, Slurm versus K8s | Queueing and fair-share by tenant, gang scheduling for training | Starvation and idle fragmentation | Utilization and cost per GPU-hour |
| K8s GPU | RDMA, InfiniBand, NCCL, topology awareness | Place multi-node jobs on the same fabric and rail | Poor placement can cut training throughput sharply | Multi-node training for TaaS |
| SPA and BFF | BFF, OpenAPI, contract tests, OIDC with PKCE | One BFF per experience owns aggregation and session security | BFF sprawl and duplicated logic | Customer console and admin portal |
| Sovereign AI | Data residency, tenant isolation, audit logs, BYOK | Policy as code with OPA and evidence for auditors | Compliance by spreadsheet drifts from reality | PDPA, ISO 27001, IM8 evidence |
| Observability | DCGM metrics, OTel traces, TTFT and tokens per second | SLOs on TTFT, p99 latency and GPU utilization per tenant | Averages hide tail latency and idle GPUs | MaaS inference SLOs and chargeback |

## Vinod's Proof-Point Matrix (Instant Recall)

| Topic | CV proof | Verified metric |
| :--- | :--- | :--- |
| Bare-metal and private cloud | Equinix Metal provisioning with Tinkerbell and Nutanix, K8s via Cluster API and Crossplane, custom CRD reconciliation for API gateway provisioning | Principal Engineer, May 2018 to Dec 2023 |
| Team leadership | Led Equinix engineers, then MOH NAD core platform team, Architecture Review Board member | Up to 15 engineers at Equinix, 5 to 10 at MOH NAD |
| Monolith decomposition | Strangler fig plus Kafka decoupling of a live monolith with zero downtime | 50,000 calls/sec, availability 98% to 99.8% |
| Billing and orders APIs | Owned portal APIs with parallel API versions | Millions of requests/day, 99.5% SLO |
| Kafka event bus | Org-wide multi-tenant bus with schema compatibility checks and lag monitoring | Eliminated a class of cross-team incidents |
| Billing-path pipeline | Log ingestion for the billing path | No-data-loss and ordering guarantees |
| Zero-trust sovereign platform | EKS on Singapore GCC CStack, VPC Lattice, classification-isolated namespaces, no internet-zone workloads | 25+ government apps, 3 isolated namespaces |
| Identity and compliance | SPIFFE/SPIRE with IRSA and Pod Identity, IM8 control validation | 20+ IM8 controls, caught audit-failing mapping errors |
| AI and data platform | Analytics on Glue, Kinesis, Spark and Databricks, MLOps with shadow deployments, Graph RAG | HA analytics platform (no throughput figure claimed) |
| Governance as a product | Backstage IDP with OPA-gated self-service and tiered common-code library | Auth, encryption SDK and audit logging as shared libraries |
| Observability | Early Istio and distributed tracing (Zipkin, Fluentd, Kafka), zero-code-change logging across Java, Scala, Node.js and Python | Four languages, one logging framework |
| AI for SRE | Directed 2023 LLaMA-based agentic AI pilot and semantic search caching | A pilot, not a production claim |
| GPU scheduling analogue | Juniper device farm scheduler with reservation queues, priority allocation and timeout release | Adjacent to GPU quotas, not GPU hands-on |
| Java and Spring | Spring Boot and FastAPI monolith-to-microservices at NITYO, Spring MVC and OpenStack at Juniper | About 10% faster APIs from Postgres tuning |
| Certifications | AWS Certified Solutions Architect Professional and Associate | Both held |

## Strategic Questions to Ask the Singtel RE:AI Hiring Panel

### Q9.1: How do you define success for this Associate Director role in the first 6 and 12 months?
- **Target Persona:** VP Engineering or hiring manager.
- **Why This Signals AD Seniority:** It shows you think in outcomes and operating cadence, and it lets you align on measurable goals (platform SLOs, delivery predictability, team health) before accepting scope.
- **What to Listen For (Red/Green Flags):**
  - Green: concrete outcomes such as GPU utilization, onboarding time for new tenants, incident rate or release cadence, with named owners.
  - Red: vague answers like "just keep things running", or a list of conflicting priorities with no trade-off guidance.

### Q9.2: How is the engineering organisation structured today, and where do you expect the Associate Director to delegate versus stay hands-on?
- **Target Persona:** VP Engineering or hiring manager.
- **Why This Signals AD Seniority:** It signals you plan to scale through Team Leads, with clear decision rights, and it surfaces whether the role is a player-coach or a pure management seat.
- **What to Listen For (Red/Green Flags):**
  - Green: established Team Leads, clear ownership boundaries, and a documented RFC or ADR process.
  - Red: the AD is expected to be the sole technical decision maker for every squad, or leads have no real authority.

### Q9.3: Where do engineering and product disagree most today when prioritizing between new GPU offerings and platform reliability?
- **Target Persona:** Product and commercial leadership.
- **Why This Signals AD Seniority:** It shows you understand the tension between roadmap speed and operability, and you want an explicit prioritization framework instead of ad hoc escalations.
- **What to Listen For (Red/Green Flags):**
  - Green: a shared roadmap forum, error budgets or SLOs used to arbitrate, and honest acknowledgement of past trade-offs.
  - Red: commitments made to customers before engineering is consulted, or no agreed definition of done for launches.

### Q9.4: How are GPUaaS, MaaS and TaaS usage metered and billed today, and how do you reconcile metering against what finance invoices?
- **Target Persona:** Product and commercial leadership.
- **Why This Signals AD Seniority:** Metering accuracy is directly tied to revenue and customer trust, and the question draws on your Equinix billing-path work without overclaiming GPU specifics.
- **What to Listen For (Red/Green Flags):**
  - Green: an event-based usage pipeline, a reconciliation process, tenant-visible usage dashboards, and audit trails.
  - Red: manual spreadsheets, batch scripts without ownership, or disputes resolved case by case.

### Q9.5: What is the split of responsibilities between the RE:AI platform team, Paragon orchestration and the Nxera data centre operations teams?
- **Target Persona:** Infrastructure, Nxera and Paragon leads.
- **Why This Signals AD Seniority:** It shows you map dependencies across organisational boundaries early, which is where most multi-team platform delays and incidents originate.
- **What to Listen For (Red/Green Flags):**
  - Green: clearly documented interfaces and runbooks, shared on-call or escalation paths, and defined SLAs between teams.
  - Red: unclear ownership of provisioning, firmware or network faults, or finger-pointing about past incidents.

### Q9.6: What are your current GPU fleet utilization, fragmentation and queueing pain points, and which sharing models (MIG, time-slicing, Kueue or Slurm) are in use?
- **Target Persona:** Infrastructure, Nxera and Paragon leads.
- **Why This Signals AD Seniority:** It connects scheduling mechanics to cost per GPU-hour and tenant fairness, the real business levers, and it invites a candid conversation about technical debt.
- **What to Listen For (Red/Green Flags):**
  - Green: utilization is measured per tenant with DCGM or equivalent, isolation tiers are defined, and quotas are policy driven.
  - Red: no utilization data, ad hoc manual allocation, or a single sharing mode for every workload and tenant type.

### Q9.7: How do you evidence compliance with PDPA, ISO 27001 and IM8 for sovereign AI customers, and how much of it is automated?
- **Target Persona:** Peer leads in security, compliance and architecture.
- **Why This Signals AD Seniority:** It reflects your MOH IM8 and zero-trust experience and shows that you treat compliance as an engineering system with continuous evidence, not a yearly audit scramble.
- **What to Listen For (Red/Green Flags):**
  - Green: policy as code, automated control evidence, clear data residency boundaries and tenant isolation tests.
  - Red: compliance owned by one person, manual evidence gathering, or exceptions with no expiry.

### Q9.8: How do the product engineering teams handle on-call, incident review and error budgets today?
- **Target Persona:** Peer leads in SRE and engineering.
- **Why This Signals AD Seniority:** It shows you care about sustainable operations and learning culture, and it exposes the incident maturity you will inherit.
- **What to Listen For (Red/Green Flags):**
  - Green: blameless post-incident reviews with tracked actions, SLOs with error budgets, and a rotation that is humanely staffed.
  - Red: heroics culture, repeated incidents with the same root cause, or no clear incident commander role.

### Q9.9: What technical decision from the last year would you make differently, and how did the team learn from it?
- **Target Persona:** Peer leads across engineering and architecture.
- **Why This Signals AD Seniority:** It invites candour about technical debt and decision quality, and it shows you evaluate culture and governance, not just the tech stack.
- **What to Listen For (Red/Green Flags):**
  - Green: a specific example, an ADR or retrospective that captured the lesson, and visible changes in the process afterward.
  - Red: defensive or generic answers, or blame placed on a single team or person.
