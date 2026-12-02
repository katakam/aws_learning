---
id: module-05
number: "05"
title: "Kubernetes, Private Cloud & GPU Scheduling"
short_title: "K8s & GPU Scheduling"
badge: "Superpower + GPU Bridge"
read_time: "20 min"
description: "CRDs/operators, NVIDIA GPU Operator, MIG vs time-slicing vs MPS, Kueue/Volcano gang scheduling vs Slurm, RDMA/InfiniBand, AI storage, and hard vs soft multi-tenancy."
---

## Executive Summary

| Pillar | Core Architectural Principle | Singtel RE:AI Anchor | Vinod's Proof Point |
| :--- | :--- | :--- | :--- |
| Operator Pattern & CRDs | Declare desired state in a CRD and let an idempotent reconciliation loop converge reality toward it. Platform APIs become Kubernetes-native. | GPUaaS, MaaS and TaaS tenants request capacity through declarative resources that Paragon-style orchestration reconciles. | Equinix Metal K8s provisioning with Cluster API and Crossplane, plus a custom CRD with reconciliation logic for API gateway provisioning. |
| GPU on Kubernetes | The NVIDIA GPU Operator manages drivers, container toolkit, device plugin and DCGM as one lifecycle. Pick the sharing mode by isolation need. | H100/H200 fleets must be sliced for MaaS and inference yet dedicated for training and sovereign tenants. | Strong adjacent bridge: bare-metal fleet lifecycle at Equinix Metal and the Juniper device farm scheduler. GPU mechanics themselves are learned, not shipped. |
| AI Job Scheduling | Training needs all-or-nothing gang admission with quotas and preemption. Inference needs autoscaled, latency-bound serving. | Fair-share across tenants drives GPU utilization and therefore margin. | Juniper device farm scheduler with reservation queues, priority allocation and timeout release maps directly to quota, priority and reclaim. |
| Networking & Storage for AI | Collective communication needs a lossless RDMA fabric. Checkpoints and datasets need parallel file systems with an object tier behind them. | Multi-node H100/H200 training is bound by fabric and storage, not just GPU count. | Bare-metal networking and provisioning at Equinix Metal, plus S3-based data platform work at MOH. RDMA tuning itself is an adjacent topic. |
| Multi-Tenancy | Choose the isolation tier by the threat model and compliance regime, then enforce it with layered controls. | Sovereign AI, PDPA, ISO 27001 and IM8 push regulated tenants to hard isolation. | MOH zero-trust EKS on GCC CStack with 3 classification-isolated namespaces, SPIFFE/SPIRE, OPA, Istio at Equinix. |

## Architecture & System Diagrams

```mermaid
flowchart TD
    A["Tenant Workloads (Training Jobs and Inference Services)"] --> B["Kueue ClusterQueues and LocalQueues (quota, cohorts, preemption)"]
    B --> C["Kubernetes Scheduler (gang admitted pods)"]
    C --> D["NVIDIA Device Plugin (advertises nvidia.com/gpu and MIG resources)"]
    D --> E["Sharing Mode per Node Pool"]
    E --> E1["Whole GPU (dedicated training)"]
    E --> E2["MIG Slices (hardware isolated inference)"]
    E --> E3["Time-Slicing (dev and notebooks, no memory isolation)"]
    E --> E4["MPS (concurrent kernels, shared context)"]
    F["NVIDIA GPU Operator"] --> G["Driver, Container Toolkit, MIG Manager, DCGM Exporter, Node Feature Discovery"]
    G --> D
    E1 --> H["H100 / H200 Bare-Metal Nodes"]
    E2 --> H
    E3 --> H
    E4 --> H
    H --> I["DCGM Metrics to Prometheus (utilization and metering input)"]
```
*The GPU Operator owns the node-level software lifecycle while Kueue owns admission and fairness above the scheduler. The sharing mode is a per-node-pool decision that trades isolation against utilization.*

```mermaid
flowchart LR
    subgraph SG1["Soft Multi-Tenancy (shared control plane)"]
        S1["Namespace per Tenant"] --> S2["ResourceQuota and LimitRange"]
        S2 --> S3["NetworkPolicy or Cilium Policy"]
        S3 --> S4["OPA Gatekeeper or Kyverno Admission Policy"]
    end
    subgraph SG2["Medium Isolation (virtual control plane)"]
        M1["vCluster per Tenant"] --> M2["Dedicated API Server and CRDs"]
        M2 --> M3["Synced Pods on Shared Nodes"]
    end
    subgraph SG3["Hard Multi-Tenancy (dedicated everything)"]
        H1["Cluster API Cluster per Tenant"] --> H2["Dedicated Node Pool or Bare-Metal Hosts"]
        H2 --> H3["Dedicated VLAN or VRF and Storage Namespace"]
        H3 --> H4["Own KMS Keys and Audit Trail"]
    end
    SG1 -->|"more isolation and cost"| SG2
    SG2 -->|"more isolation and cost"| SG3
```
*Isolation increases left to right and so does cost per tenant. Regulated sovereign tenants land on the right while internal teams and trials stay on the left.*

## Associate Director Interview Q&As

### Q5.1: Explain the Kubernetes operator pattern. How would you use CRDs and reconciliation loops to build a GPU cloud control plane?
- **Executive Answer (30-Second Pitch):** An operator pairs a CRD, which is the declarative API, with a controller that continuously reconciles observed state toward desired state. For a GPU cloud, tenant resources such as a GPU cluster or a model endpoint become CRDs, so the same GitOps, RBAC and audit machinery applies to every product. I treat reconciliation as an idempotent, level-triggered loop rather than a workflow script.
- **Architectural Breakdown & Trade-Offs:**
  - Level-triggered reconciliation tolerates missed events and restarts, which suits hardware that fails in unpredictable ways.
  - Status conditions, finalizers and owner references define the lifecycle contract. Weak finalizer design is the classic cause of stuck deletions and leaked GPUs.
  - CRD versioning with conversion webhooks must follow the same deprecation discipline as public REST APIs.
  - Build versus buy: reuse Cluster API, Crossplane and Kueue for commodity concerns and write custom operators only for differentiated product logic.
- **Associate Director Lens:** I would set an operator standard across squads covering idempotency tests, rate limiting, leader election, SLOs on reconcile latency, and an ADR gate before anyone creates a new CRD.
- **Vinod's Proof Point:** At Equinix Metal I worked on Kubernetes cluster provisioning with Cluster API and Crossplane, and built a custom CRD with reconciliation logic for API gateway provisioning.
- **Follow-Up Trap:** **Probing Q:** Why not just call cloud APIs from a workflow engine? - **Counter:** Workflows are edge-triggered and drift silently, while reconcilers continuously heal drift and give one declarative contract with built-in RBAC, audit and GitOps.

### Q5.2: What does the NVIDIA GPU Operator do, and how do device plugins expose GPUs to Kubernetes?
- **Executive Answer (30-Second Pitch):** The GPU Operator is an operator that installs and lifecycle-manages everything a node needs to run GPU pods: driver, container toolkit, device plugin, MIG manager, DCGM exporter and Node Feature Discovery labels. The device plugin advertises extended resources such as nvidia.com/gpu to the kubelet so the scheduler can place pods against them. Together they turn a fleet of H100/H200 hosts into a schedulable, observable pool.
- **Architectural Breakdown & Trade-Offs:**
  - Driver containers simplify upgrades on a general OS image, but pre-baked drivers in a golden image give faster boots and fewer moving parts on bare metal.
  - GPUs are integer extended resources by default, so the scheduler has no notion of memory, topology or NVLink unless you add labels, MIG profiles or topology-aware plugins.
  - Driver, CUDA and kernel version skew is the biggest operational risk, so upgrades need canary node pools and automated rollback.
  - DCGM exporter feeds Prometheus with utilization, memory and XID error signals that drive both health remediation and metering.
- **Associate Director Lens:** I would publish a supported GPU node image matrix, own the upgrade runbook as a platform product, and keep tenant squads from pinning their own drivers.
- **Vinod's Proof Point:** This is an adjacent bridge. At Equinix Metal I worked on bare-metal compute provisioning with Tinkerbell and Nutanix and K8s cluster provisioning, which is the same node lifecycle problem that the GPU Operator automates. The GPU-specific components are an area I would be ramping on.
- **Follow-Up Trap:** **Probing Q:** A node shows zero allocatable GPUs after an upgrade, so how do you triage? - **Counter:** Check the operator pod rollout, driver container logs, nvidia-smi on the host, device plugin registration with the kubelet, then cordon the node and roll back the image while the fleet stays healthy.

### Q5.3: Compare MIG, time-slicing and MPS. How do you choose for multi-tenant H100/H200 capacity?
- **Executive Answer (30-Second Pitch):** MIG partitions a GPU in hardware with dedicated memory and compute slices and fault isolation, so it is the only sharing mode I would offer across untrusted tenants. Time-slicing oversubscribes a GPU by context switching with no memory or fault isolation, so it fits dev and notebook pools. MPS lets multiple processes run kernels concurrently on one context, which improves utilization for cooperative workloads but offers weak isolation.
- **Architectural Breakdown & Trade-Offs:**
  - MIG gives predictable latency and QoS per slice but uses fixed profiles, can strand capacity, and needs a reconfiguration drain to change layout.
  - Time-slicing gives the highest flexibility and utilization but one tenant can exhaust memory or crash the shared context and there is no performance guarantee.
  - MPS suits many small inference processes from one trust domain, but a fault in one client can affect others.
  - Large multi-node training should take whole GPUs, because slicing breaks NVLink topology and collective performance.
- **Associate Director Lens:** I would map each sharing mode to a product tier and SLA, publish the matrix to sales and tenants, and review utilization versus stranded capacity monthly with finance.
- **Vinod's Proof Point:** This is a bridge area. The Juniper device farm scheduler, with reservation queues, priority allocation and timeout release, taught me the same tension between exclusive allocation and utilization, and MOH namespace isolation taught the isolation-first mindset.
- **Follow-Up Trap:** **Probing Q:** Can time-slicing back a paid GPUaaS tier for external tenants? - **Counter:** Not with isolation or latency promises, because there is no memory fence or QoS, so I would restrict it to internal dev pools and sell MIG or whole GPUs with an SLA.

### Q5.4: How do you schedule distributed training versus inference on Kubernetes? Where do Kueue, Volcano, KServe and vLLM fit?
- **Executive Answer (30-Second Pitch):** Training is a batch gang problem. All workers must start together or none should, otherwise partial allocation deadlocks the cluster, so I use Kueue or Volcano for gang admission, quotas and preemption. Inference is a latency-bound serving problem, so I use KServe or plain Deployments with vLLM or Triton and autoscale on queue depth and token latency. The two share a GPU pool through quota cohorts and priority classes.
- **Architectural Breakdown & Trade-Offs:**
  - Kueue is a job-level admission controller that works with the default scheduler, and it is lighter and more upstream-aligned than Volcano, which replaces the scheduler and offers richer gang and topology policies.
  - ClusterQueues with cohorts and borrowing let tenants burst into idle quota, and preemption reclaims it, which raises utilization while keeping guarantees.
  - Inference needs warm capacity, because model load times of minutes make cold-start autoscaling a latency risk, so keep a reserved floor and scale above it.
  - Checkpoint-aware preemption protects long training runs, so preempt inference-adjacent batch work first and never mid-checkpoint.
- **Associate Director Lens:** I would define queue and priority policy as a governed artifact, with tenant quota reviews, wait-time SLOs and a chargeback view, so contention is a visible business decision rather than an ad hoc fight.
- **Vinod's Proof Point:** The Juniper device farm scheduler had reservation queues, priority allocation and timeout release, which is very close to quota, priority and reclaim in GPU scheduling. I have not run Kueue or Volcano in production, so I frame this as a strong conceptual bridge.
- **Follow-Up Trap:** **Probing Q:** A 64-GPU job is starved by many small jobs, so what do you do? - **Counter:** Use gang admission with reservation or backfill limits, per-queue guaranteed quota and preemption of borrowed capacity, and report wait time as an SLO.

### Q5.5: Slurm or Kubernetes for AI training? When would you run both?
- **Executive Answer (30-Second Pitch):** Slurm is the mature HPC scheduler with topology-aware placement, fast gang start and a researcher-friendly workflow, while Kubernetes gives a unified platform for services, multi-tenancy, APIs and ecosystem tooling. For a multi-tenant GPU cloud, I would make Kubernetes the control plane and product surface and keep Slurm where large research tenants expect it, either side by side or via Slurm-on-Kubernetes projects. The decision is about tenant personas and operability, not technology fashion.
- **Architectural Breakdown & Trade-Offs:**
  - Slurm strengths are batch throughput, fair-share, backfill, topology-aware placement and decades of HPC user habits.
  - Kubernetes strengths are multi-tenant APIs, RBAC, GitOps, inference serving, one operational model and a rich operator ecosystem. Gang scheduling needs Kueue or Volcano add-ons.
  - Running both splits the GPU pool, so use static partitioning, or a shared pool with a single arbiter, to avoid stranded capacity.
  - Migration cost is mostly user retraining and job script rewrites, so offer a Slurm-compatible interface for researchers.
- **Associate Director Lens:** I would run a persona study with anchor tenants, measure utilization and wait time on a pilot, and make the call as an ADR with an explicit exit path.
- **Vinod's Proof Point:** This is adjacent experience. The Juniper device farm scheduler was a purpose-built reservation and priority scheduler, and at Equinix Metal I built Kubernetes platform provisioning. I have not operated Slurm clusters.
- **Follow-Up Trap:** **Probing Q:** Your biggest research customer insists on Slurm, so do you say no? - **Counter:** No, I offer Slurm as a managed tenant service on dedicated nodes with the same metering and isolation, and revisit consolidation once utilization data justifies it.

### Q5.6: Why do RDMA, InfiniBand, RoCE and GPUDirect matter for multi-node training, and how do they affect the platform design?
- **Executive Answer (30-Second Pitch):** Distributed training exchanges gradients through collective operations such as all-reduce on every step, so network latency and bandwidth set training efficiency as much as GPU count. InfiniBand or lossless RoCE gives RDMA, which bypasses the CPU and kernel, and GPUDirect RDMA lets NICs read and write GPU memory directly. The platform must therefore treat the fabric as a scheduled, monitored, tenant-isolated resource.
- **Architectural Breakdown & Trade-Offs:**
  - InfiniBand offers a purpose-built lossless fabric with mature collectives and partition keys for isolation, but needs specialist skills and a separate vendor stack.
  - RoCE runs RDMA over Ethernet, so it reuses Ethernet operations and tooling, but it demands careful PFC and ECN tuning to avoid congestion collapse.
  - Kubernetes needs multi-NIC support through Multus or SR-IOV, the NVIDIA Network Operator, and topology-aware placement so a job stays within a rail-optimized leaf group.
  - Tenant isolation on the fabric uses InfiniBand partition keys or VRF and VLAN segmentation, and the inference path has different needs, since it is mostly north-south traffic.
- **Associate Director Lens:** I would involve network engineering early, define fabric SLOs such as collective bandwidth and error rates, and put fabric health into the same on-call and capacity review as GPUs.
- **Vinod's Proof Point:** This is a bridge area. At Equinix Metal I worked on bare-metal provisioning and the networking concerns of a private cloud, but I have not tuned RDMA fabrics myself, so I would pair with a fabric specialist and own the platform integration.
- **Follow-Up Trap:** **Probing Q:** A 128-GPU job runs at half the expected speed, so where do you look? - **Counter:** Compare NCCL bus bandwidth to the baseline, then check topology placement, link errors, PFC and ECN counters, a straggler node and mismatched NIC-to-GPU affinity before blaming the framework.

### Q5.7: How would you design storage for AI, with parallel file systems like Lustre or WEKA and NVMe versus S3-compatible object storage for datasets and checkpoints?
- **Executive Answer (30-Second Pitch):** I use a tiered design. A high-throughput parallel file system or local NVMe serves hot datasets and fast checkpoint writes so GPUs never wait on I/O, while S3-compatible object storage is the durable, cheap, multi-tenant system of record for datasets, model artifacts and older checkpoints. The platform automates movement between tiers.
- **Architectural Breakdown & Trade-Offs:**
  - Lustre or WEKA give POSIX semantics, very high aggregate throughput and low metadata latency, but cost more per terabyte and need specialist operations and tenant quota controls.
  - Object storage scales cheaply with a rich API and lifecycle policies, but has higher latency and weaker POSIX behavior, so it is best used with caching or prefetch layers.
  - Checkpoint cost is real: a stalled checkpoint idles hundreds of GPUs, so use asynchronous or sharded checkpoints to local NVMe and then drain to object storage.
  - Sovereign requirements demand encryption at rest with tenant-scoped keys, in-country residency and per-tenant namespaces.
- **Associate Director Lens:** I would size storage by GPU-hours idled per checkpoint and publish storage tiers with price and SLO to tenants, so the cost trade-off is explicit.
- **Vinod's Proof Point:** At MOH I architected the HA analytics and data platform on Glue, Kinesis, Spark and Databricks, including object-store based data flows. Parallel file systems like Lustre or WEKA are an adjacent topic for me.
- **Follow-Up Trap:** **Probing Q:** Why not put everything on the parallel file system? - **Counter:** The cost per terabyte and the blast radius of a shared metadata service make it a poor system of record, so I keep it as a hot tier and use object storage for durability and lifecycle.

### Q5.8: Hard versus soft multi-tenancy on Kubernetes: how do you decide between namespaces, vCluster and cluster-per-tenant using Cluster API?
- **Executive Answer (30-Second Pitch):** Soft multi-tenancy uses namespaces with quotas and policy on a shared control plane, so it is cheapest but its blast radius is shared. vCluster gives each tenant a virtual control plane and its own CRDs on shared nodes, and Cluster API gives a dedicated cluster and node pool or bare-metal hosts per tenant. I pick the tier from the threat model and compliance regime, then price it into the product.
- **Architectural Breakdown & Trade-Offs:**
  - Namespaces are efficient but share the API server, CRDs, kernel and admission webhooks, so noisy-neighbor and escape risks stay shared.
  - vCluster solves CRD and cluster-admin conflicts cheaply, but workloads still share node kernels, so it is not a hard boundary for hostile tenants.
  - Cluster API per tenant gives the strongest boundary with independent upgrades, but costs more in control planes, idle capacity and fleet operations.
  - GPU tenants can add dedicated node pools or whole bare-metal hosts, so a tenant never shares a kernel or a GPU context with another.
- **Associate Director Lens:** I would define a tenancy tier catalog tied to data classification and contract, and require a security review and ARB sign-off before any tenant moves down to a softer tier.
- **Vinod's Proof Point:** At MOH I architected the zero-trust EKS platform on GCC CStack serving 25+ government apps with 3 classification-isolated namespaces, and at Equinix Metal I worked with Cluster API and Crossplane for cluster provisioning.
- **Follow-Up Trap:** **Probing Q:** Can namespaces be enough for a regulated sovereign tenant? - **Counter:** Only if the regulator and data classification allow shared kernels and control planes, and for most sovereign AI cases I would offer dedicated nodes or a dedicated cluster.

### Q5.9: How do Cilium, Istio, OPA Gatekeeper and Kyverno combine to enforce isolation in a multi-tenant GPU platform?
- **Executive Answer (30-Second Pitch):** I treat isolation as layered controls. Cilium or NetworkPolicy gives default-deny network segmentation, Istio gives mTLS identity and L7 authorization between services, and OPA Gatekeeper or Kyverno gives admission-time guardrails on what a tenant may deploy. Each layer fails safe independently, and all of them are managed as code.
- **Architectural Breakdown & Trade-Offs:**
  - Cilium with eBPF offers efficient identity-based policy and flow observability, but a sidecar mesh like Istio adds latency and operational cost that matters on inference paths.
  - Kyverno is Kubernetes-native YAML and easy for platform squads to adopt, while OPA Gatekeeper uses Rego and is stronger when one policy engine must span many systems.
  - Typical GPU guardrails are no privileged pods, approved images and registries, mandatory queue labels, GPU limits within quota and no hostPath mounts.
  - Policy needs audit mode first, exception workflows and a test harness, otherwise it blocks tenants and creates shadow clusters.
- **Associate Director Lens:** I would run policies through a versioned repository with owners, tests and an exception SLA, and report violation trends to security and compliance for PDPA, ISO 27001 and IM8 evidence.
- **Vinod's Proof Point:** At MOH I built a Backstage IDP with OPA-gated self-service provisioning and used SPIFFE/SPIRE identity validated against 20+ IM8 controls. At Equinix I was an early adopter of Istio with distributed tracing.
- **Follow-Up Trap:** **Probing Q:** A new policy breaks 30 tenant deployments on Monday, so what went wrong? - **Counter:** It skipped audit mode and staged rollout, so the fix is dry-run first, canary namespaces, a published exception path and policy changes treated as releases.

### Q5.10: How do you keep a private GPU cloud highly utilized and accurately metered while running on Kubernetes?
- **Executive Answer (30-Second Pitch):** Utilization is the margin of a GPU cloud, so I measure allocated versus actually used GPU time with DCGM metrics, reduce stranded capacity with queue cohorts and right-sized sharing modes, and automate health remediation for failing nodes. Metering uses the same signals, reconciled against scheduler allocation records, so billing is explainable to tenants.
- **Architectural Breakdown & Trade-Offs:**
  - Separate allocation hours, which tenants usually pay for, from utilization, which drives internal efficiency, and report both.
  - Cohort borrowing, backfill and spot-like preemptible tiers reclaim idle quota, but must respect training checkpoint safety.
  - Automated node health checks and draining on XID errors protect job success rates and SLOs, while repair time drives effective capacity.
  - Metering needs idempotent, ordered usage events and reconciliation, so the Kafka-based usage pipeline should be the source for the billing path.
- **Associate Director Lens:** I would own a single GPU scorecard with allocation, utilization, queue wait, job success rate and cost per GPU-hour, reviewed with product, finance and tenant leads.
- **Vinod's Proof Point:** At Equinix Metal I owned billing and orders portal APIs with a 99.5% SLO and built a billing-path log ingestion pipeline with no-data-loss and ordering guarantees, and the Juniper device farm scheduler handled timeout release of reserved devices.
- **Follow-Up Trap:** **Probing Q:** A tenant disputes GPU billing for a job that crashed early, so how do you resolve it? - **Counter:** Reconcile scheduler allocation events, node health events and DCGM samples against the usage ledger, apply the published crash-credit policy and keep the evidence trail auditable.
