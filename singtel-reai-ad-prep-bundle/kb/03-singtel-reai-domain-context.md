# Singtel RE:AI — Domain & Platform Context

## What is Singtel RE:AI?
Singtel RE:AI (under Singtel Digital InfraCo, paired with Nxera sustainable AI-ready data centres) is Singtel's enterprise and sovereign AI Cloud platform for Singapore and Southeast Asia.

## Core Service Tiers
1. **GPU-as-a-Service (GPUaaS):** On-demand NVIDIA GPU compute (H100, H200 clusters) for training, fine-tuning, and inference without customer capex.
2. **Model-as-a-Service (MaaS):** Managed access to foundation/open-weight models or BYO-Model hosting without managing GPU infra.
3. **Token-as-a-Service (TaaS):** Metered LLM inference consumption with intelligent routing, governance, RBAC, customer-controlled encryption keys, model allowlists, and token-level audit logs (Sovereign AI / PDPA-compliant in Singapore).
4. **Infrastructure-as-a-Service (IaaS):** Core compute, high-speed networking, and AI storage.
5. **Paragon Orchestration:** Singtel's patented orchestration layer unifying compute, networks (5G/fixed/quantum-safe), AI workspaces, and multi-cloud/partner GPU capacity (e.g., ecosystem partners like Nscale, Vultr, GMI Cloud).

## Why Product Engineering Matters Here (What the AD Owns)
The Java / Spring Boot / Kafka / Kubernetes / SPA control plane is the **brains and commercial engine** of RE:AI:
- **Self-Service Portal (SPA + BFF):** Tenant onboarding, GPU/cluster provisioning, model catalog, usage dashboards, quota management.
- **Control Plane APIs (Java/Spring Boot):** Resource lifecycle orchestration, IAM/RBAC, multi-tenant isolation, quota enforcement, Paragon integration.
- **Metering, Billing & Audit Pipeline (Kafka):** Accurate, no-data-loss metering of GPU-seconds and LLM tokens (TaaS) for billing, cost visibility, and compliance auditing.
- **Workload Orchestration (Kubernetes + GPU Infra):** Scheduling containerized AI jobs, MIG/time-slicing, multi-tenant network/storage isolation, observability (DCGM GPU metrics + OpenTelemetry).
- **Sovereign & Enterprise Trust:** Data residency in Singapore, ISO/IEC 27001, PDPA, customer-managed keys, strict tenant isolation for Government, FSI, and Healthcare.
