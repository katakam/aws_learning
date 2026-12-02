---
id: module-04
number: "04"
title: "Event-Driven Architecture & Kafka at Scale"
short_title: "Kafka & Event-Driven"
badge: "Superpower"
read_time: "20 min"
description: "Kafka durability (ISR, acks=all), partition key design, Outbox + idempotency vs EOS, Schema Registry governance, DLTs/retries, multi-tenant quotas, and Spring Kafka patterns."
---

## Executive Summary

| Capability | Core Architectural Standard | Singtel RE:AI Context | Vinod's Proof Point |
| :--- | :--- | :--- | :--- |
| **Durable Log Fundamentals** | Replication factor 3, `acks=all`, `min.insync.replicas=2`, unclean leader election off, idempotent producers on by default | GPU-second and token usage events cannot be lost between control plane and invoice | Billing-path log ingestion pipeline at Equinix with no-data-loss and ordering guarantees |
| **Partition Key Design** | Key by the entity whose order matters (tenant plus resource), watch hot partitions, size partition count up front | Per-tenant GPUaaS/TaaS ordering for usage start/stop events without one noisy tenant starving others | Billing-path ordering guarantees plus an org-wide multi-tenant bus |
| **Delivery Semantics** | At-least-once plus idempotent consumers plus Transactional Outbox as the default, EOS only inside Kafka-to-Kafka hops | Billing accuracy is a financial and PDPA audit concern, so duplicates must be harmless | Kafka decoupling during the 50,000 calls/sec monolith decomposition (98% to 99.8% availability) |
| **Schema Governance** | Schema Registry with Avro or Protobuf, BACKWARD (or FULL) compatibility enforced in CI, no breaking change without a new topic | Metering schemas shared by portal, Paragon integration, billing and audit squads | Schema compatibility checks on the Equinix org-wide Kafka bus |
| **Failure Handling** | Bounded non-blocking retries, Dead Letter Topics with replay tooling, lag and age-of-oldest-message alerting | Poison usage events must never block invoicing for every other tenant | Lag monitoring on the org-wide bus, which removed a class of cross-team incidents |
| **Multi-Tenant Isolation** | Client quotas (produce/fetch/request), ACLs per tenant principal, topic naming and retention policy, per-tenant lag dashboards | Sovereign AI tenants (Government, FSI, Healthcare) need isolation and auditability on shared infrastructure | Multi-tenant event bus used by many Equinix teams, plus the MOH classification-isolated namespace model |
| **Spring Kafka Patterns** | Concurrency matched to partitions, manual acks after commit, `DefaultErrorHandler` with backoff, `DeadLetterPublishingRecoverer` | Java/Spring Boot control plane is the commercial engine of RE:AI | Led Kafka-based pipelines at Equinix in a Java/Scala/Node.js/Python estate (bridge area for modern Spring Kafka APIs) |

## Architecture & System Diagrams

```mermaid
flowchart LR
    A["Control Plane API (Spring Boot)"] -->|"1 local DB transaction"| B["Tenant DB: usage tables plus outbox table"]
    B -->|"2 CDC or poller reads outbox"| C["Outbox Relay (Debezium or poller)"]
    C -->|"3 acks=all, idempotent producer, key=tenantId"| D["Kafka: usage.events (RF=3, min.insync.replicas=2)"]
    D -->|"4 consumer group"| E["Metering Consumer (dedupe by eventId)"]
    E -->|"5 upsert in one DB transaction"| F["Usage Ledger DB (unique constraint on eventId)"]
    F -->|"6 aggregate"| G["Billing Service (invoices per tenant)"]
    E -.->|"poison or exhausted retries"| H["usage.events.DLT"]
```
*The outbox makes the business write and the event publication atomic, so no event is lost on a crash between DB commit and Kafka send. The consumer dedupes on eventId in the same transaction as the ledger upsert, so at-least-once delivery yields exactly-once billing effects.*

```mermaid
flowchart TD
    P["Producer Service"] -->|"Avro or Protobuf plus schema id"| R["Schema Registry (BACKWARD compatibility)"]
    P -->|"publish"| M["usage.events (main topic)"]
    M --> C["Consumer Group (concurrency equals partitions)"]
    C -->|"success then manual ack"| OK["Committed offset"]
    C -->|"transient failure"| R1["usage.events.retry-1 (delay 10s)"]
    R1 -->|"still failing"| R2["usage.events.retry-2 (delay 1m)"]
    R2 -->|"still failing"| R3["usage.events.retry-3 (delay 10m)"]
    R3 -->|"exhausted"| D["usage.events.DLT"]
    C -->|"deserialization error or poison pill"| D
    D --> T["Triage and replay tool (ticket, fix, republish)"]
    D --> AL["Alert: DLT depth and consumer lag per tenant"]
```
*Retry topics keep the main partition flowing while transient failures back off, and the DLT quarantines poison pills with full headers for replay. The registry enforces compatibility at publish time so schema drift is caught by the producing squad, not the billing consumer.*

## Associate Director Interview Q&As

### Q4.1: Explain how Kafka stays durable. What do partitions, consumer groups, ISR, `acks=all` and `min.insync.replicas` actually guarantee, and what do they cost?
- **Executive Answer (30-Second Pitch):** A topic is a set of partitions, each an append-only replicated log with one leader and followers. Durability comes from replication factor 3 plus `acks=all` plus `min.insync.replicas=2`, which means a write is acknowledged only after at least two replicas hold it. That trades a little latency and some availability during broker loss for the guarantee that an acknowledged usage event survives any single broker failure.
- **Architectural Breakdown & Trade-Offs:**
  - **ISR (in-sync replicas):** followers that are caught up with the leader. `acks=all` waits for the full ISR, and `min.insync.replicas=2` sets the floor, so with RF=3 you tolerate one broker down and still accept writes.
  - **Failure mode to explain:** if the ISR shrinks below the floor, producers get `NotEnoughReplicas` errors. That is deliberate, because the platform chooses consistency over availability for billing data.
  - **Unclean leader election off:** an out-of-sync replica never becomes leader, so you avoid silent data loss at the cost of a partition staying offline until an ISR member returns.
  - **Consumer groups:** each partition is consumed by exactly one member of a group, so parallelism is capped by partition count. Different groups (billing, audit, analytics) read the same log independently with their own offsets.
  - **Producer side:** enable idempotence (`enable.idempotence=true`, which implies `acks=all` and bounded in-flight requests) so retries cannot create duplicates or reorder within a partition. Transactions add atomic multi-partition writes on top.
  - **Cost levers:** RF=3 triples storage and cross-AZ or cross-rack traffic. Rack-aware placement across Nxera halls keeps the guarantee real, and tiered storage can cut retention cost.
- **Associate Director Lens:** I publish a platform-wide "durability profile" (RF, `acks`, `min.insync.replicas`, idempotence on) as the default for any topic carrying money or audit data, and require an ADR for any squad that wants a weaker profile. That keeps ten squads from each reinventing and misconfiguring durability.
- **Vinod's Proof Point:** At Equinix I built the billing-path log ingestion pipeline with no-data-loss and ordering guarantees, and ran an org-wide multi-tenant Kafka bus with lag monitoring. The durability posture for the billing path was the part I never let teams negotiate.
- **Follow-Up Trap:** **Probing Q:** Does `acks=all` mean no data loss even if `min.insync.replicas=1`? - **Counter:** No, because `acks=all` only waits for the current ISR, which can shrink to just the leader. Without a floor of 2 the leader alone can acknowledge and then die, so the two settings must be set together.

### Q4.2: How do you design partition keys for tenant and billing events when ordering and throughput pull in opposite directions?
- **Executive Answer (30-Second Pitch):** Kafka only orders events within a partition, so the key must be the entity whose ordering the business cares about. For GPU usage and token metering that is usually tenant plus resource (for example `tenantId:allocationId`), not tenant alone, so a large tenant is spread across partitions while each allocation's start, update and stop events stay ordered. I size partitions for peak consumer parallelism up front because changing them later remaps keys.
- **Architectural Breakdown & Trade-Offs:**
  - **Key = ordering domain:** start, resize and stop events for one GPU allocation must be ordered or the billed duration is wrong. Cross-allocation ordering is not needed, so do not pay for it.
  - **Hot-partition risk:** keying by `tenantId` alone sends a large GPUaaS customer to one partition and one consumer thread. Composite keys, or salting with a bounded bucket count, spread load while keeping per-entity order.
  - **Partition count:** pick from target throughput divided by per-consumer throughput, plus headroom. Adding partitions later changes `hash(key) mod N`, which breaks ordering for in-flight keys unless you drain or migrate to a new topic.
  - **Idempotent producer scope:** idempotence guarantees order and dedupe per partition only, so a bad key choice cannot be rescued by producer settings.
  - **Event time versus arrival order:** carry an event timestamp and a monotonically increasing sequence per allocation so consumers can detect and handle late or out-of-order events instead of assuming Kafka fixes it.
  - **Alternative:** a separate low-volume topic per event class (lifecycle versus high-frequency usage samples) so chatty telemetry cannot delay billing-critical lifecycle events.
- **Associate Director Lens:** Key design is a cross-squad contract, so I put it in the topic's onboarding checklist alongside schema, owner, retention and data classification. A topic without a documented key and ordering rationale does not get provisioned through the self-service flow.
- **Vinod's Proof Point:** The Equinix billing-path ingestion work required ordering and no-data-loss guarantees, and the org-wide multi-tenant bus meant I had to reason about how tenants share partitions fairly. I do not claim a specific partition count here, but I can walk through the reasoning I used.
- **Follow-Up Trap:** **Probing Q:** Your biggest tenant doubles next quarter and you need more partitions, so what breaks? - **Counter:** Key-to-partition mapping changes, so per-key ordering can break during the transition. I would create a new topic with more partitions, dual-write or replay into it, cut consumers over at a sequence boundary, and keep the idempotent ledger as the safety net.

### Q4.3: Exactly-once semantics versus at-least-once plus idempotent consumers plus Transactional Outbox: which do you standardise on for metering and billing, and why?
- **Executive Answer (30-Second Pitch):** I standardise on at-least-once delivery, a Transactional Outbox on the producing side and idempotent consumers on the receiving side, because it gives exactly-once business effects across the database and Kafka boundary. Kafka EOS (idempotent plus transactional producer and `read_committed` consumers) only covers Kafka-to-Kafka read-process-write and cannot make a database write atomic with a publish. So I use EOS selectively in stream-processing hops and not as the system-wide guarantee.
- **Architectural Breakdown & Trade-Offs:**
  - **Dual-write problem:** writing to the DB and then to Kafka can fail between the two steps. The outbox writes the event in the same local DB transaction as the state change, and a relay (CDC such as Debezium, or a poller) publishes it.
  - **Relay is at-least-once:** it can republish after a crash, so every event carries a stable `eventId` that consumers dedupe on.
  - **Idempotent consumer:** a unique constraint on `eventId` in the usage ledger, written in the same DB transaction as the effect, turns duplicates into no-ops. Natural idempotency (upsert by allocation and interval) is even better.
  - **Where EOS fits:** Kafka Streams or consume-transform-produce jobs between topics, using transactions plus `read_committed`. Costs are added latency, transaction coordinator load, and the fact that external side effects (email, invoice API, DB) are still not covered.
  - **Operational cost of outbox:** an extra table, relay lag to monitor, and housekeeping to prune published rows. Debezium adds a connector fleet to operate.
  - **Auditability:** the outbox and ledger give a replayable trail, which suits ISO 27001 evidence and billing dispute resolution.
- **Associate Director Lens:** I frame it as a standard with an escape hatch: the outbox plus idempotent consumer is the default blueprint (reference implementation and shared starter library), and EOS requires a design review. This avoids squads choosing "exactly-once" as a checkbox and then discovering it does not cover their database.
- **Vinod's Proof Point:** At Equinix the monolith decomposition at 50,000 calls/sec used Kafka decoupling with a strangler-fig approach, and the billing-path pipeline had to preserve no-data-loss and ordering. I am describing the pattern I would apply for RE:AI metering, and I am not claiming I ran Kafka transactions in production.
- **Follow-Up Trap:** **Probing Q:** Why not just turn on Kafka EOS and skip the outbox? - **Counter:** EOS cannot enlist your Postgres commit, so a crash between the DB commit and the transactional send still loses or duplicates the event. The outbox fixes the DB-to-Kafka boundary and EOS does not.

### Q4.4: How do you govern schema evolution across many squads using Schema Registry and Avro or Protobuf?
- **Executive Answer (30-Second Pitch):** Every topic has a registered schema and a compatibility mode enforced by the registry and by CI, so a producer cannot publish a change that breaks existing consumers. I default to BACKWARD (or FULL for long-lived billing topics), allow only additive changes with defaults, and treat a breaking change as a new versioned topic with a migration plan. The goal is that incompatibility is rejected in a pull request, not discovered as a consumer outage.
- **Architectural Breakdown & Trade-Offs:**
  - **Compatibility modes:** BACKWARD means new schema can read old data (upgrade consumers first), FORWARD means old consumers can read new data (upgrade producers first), FULL means both. Pick by who you can upgrade first, and for replayable billing logs FULL is safest.
  - **Safe changes:** add optional fields with defaults, never reuse or retype a field number or name, deprecate rather than delete. Protobuf field numbers and Avro defaults are the enforcement points.
  - **CI gate:** schemas live in a git repo, a pipeline runs the registry compatibility check against the latest version, and producer deploys fail if it is incompatible. Registry auto-registration is turned off in production.
  - **Breaking changes:** create `usage.events.v2`, dual-publish for a deprecation window, migrate consumers, then retire v1 with a published date.
  - **Subject naming strategy:** `TopicNameStrategy` is simplest and gives one schema lineage per topic, while record-name strategies allow multiple event types per topic at the cost of weaker per-topic governance.
  - **Trade-off:** schema discipline slows a squad by a pull request review, but it removes the hidden coupling that causes cross-team incidents. Sensitive fields (PII for PDPA) get tagged in the schema so downstream masking and retention can be automated.
- **Associate Director Lens:** I would stand up a lightweight schema council with a named owner per topic, a published compatibility policy, and a deprecation SLA, and measure breaking-change incidents as a platform KPI. Ownership sits with the producing squad, and consumers register their dependency so impact analysis is possible.
- **Vinod's Proof Point:** At Equinix I built the org-wide multi-tenant Kafka bus with schema compatibility checks, which eliminated a class of cross-team incidents. That is the same governance model I would carry to RE:AI.
- **Follow-Up Trap:** **Probing Q:** A squad says compatibility checks block their release, so can they bypass them? - **Counter:** No bypass on shared topics, but I offer a fast path: a new topic or a new optional field with a default ships the same day. Breaking changes go through a short versioned-topic migration, because one silent break in metering costs far more than a day.

### Q4.5: What is your end-to-end failure-handling design for poison pills, retries and Dead Letter Topics, and how do you alert on it?
- **Executive Answer (30-Second Pitch):** I separate transient failures from permanent ones. Transient errors (downstream timeout, lock contention) go to bounded, non-blocking retry topics with increasing delay, and permanent errors (deserialization failure, schema violation, business rule rejection) go straight to a Dead Letter Topic with full diagnostic headers. The main partition keeps moving so one bad record cannot stall every tenant's billing, and alerts fire on DLT depth and consumer lag.
- **Architectural Breakdown & Trade-Offs:**
  - **Poison pill:** a record that fails every time, such as a malformed payload. Use `ErrorHandlingDeserializer` so a bad record becomes a handled error instead of an infinite crash loop.
  - **Blocking versus non-blocking retry:** in-place retry with backoff preserves order but stalls the partition, while retry topics free the partition but can reorder events. For ordered per-allocation billing events, I keep retries short and in-place, and use retry topics only where ordering is not required or the consumer can tolerate it via sequence numbers.
  - **DLT contents:** original payload, original topic, partition, offset, exception class and stack trace headers, and a tenant id. A replay tool republishes after a fix, which is safe because consumers are idempotent.
  - **Lag alerting:** alert on lag in time (age of oldest unprocessed record) and not only in message count, per consumer group and per tenant, because 10,000 messages means different things at different throughput. Add an alert on DLT arrival rate and on any DLT for money topics.
  - **Runbook and ownership:** each DLT has an owning squad, an SLA to triage, and a dashboard. An untriaged DLT is a billing-accuracy risk and a compliance gap.
  - **Trade-off:** more topics and more operational surface, offset by faster recovery and by not letting one tenant's malformed event block others.
- **Associate Director Lens:** I make this a platform-provided capability (shared starter plus dashboards plus alert rules) so squads inherit correct behaviour by default. I review DLT age and replay success rate monthly with squad leads as a quality signal.
- **Vinod's Proof Point:** At Equinix I put lag monitoring on the org-wide Kafka bus, and I built the billing-path ingestion pipeline with no-data-loss and ordering requirements, so failure handling that never drops a record was the core design constraint. The specific retry-topic topology here is how I would apply it at RE:AI.
- **Follow-Up Trap:** **Probing Q:** A DLT is growing by thousands per hour at 2am, so what do you do? - **Counter:** First classify by exception header to see if it is one cause (schema or downstream outage) or many, then fix or roll back the cause, and bulk replay through the idempotent consumer. I also check whether the retry budget itself is hiding an outage and tighten alerting accordingly.

### Q4.6: How do you isolate tenants and protect the shared Kafka cluster from a noisy neighbour?
- **Executive Answer (30-Second Pitch):** On a shared cluster I enforce isolation at four layers: identity and ACLs per tenant or service principal, client quotas on produce, fetch and request rate, topic-level naming, retention and partition policy, and per-tenant observability. For sovereign or regulated tenants I escalate to dedicated topics or a dedicated cluster. The aim is that one tenant's burst can never degrade billing-critical flows for others.
- **Architectural Breakdown & Trade-Offs:**
  - **Authentication and ACLs:** mTLS or SASL identities per principal, prefixed ACLs by topic namespace (for example `tenant.<id>.` or `team.<name>.`), no wildcard write access, and consumer group ACLs.
  - **Quotas:** `producer_byte_rate`, `consumer_byte_rate` and `request_percentage` per client or user, so a runaway consumer or producer is throttled by the broker and not by an outage.
  - **Topic governance:** standard retention and compaction profiles, a cap on partitions per team, and self-service topic creation behind policy (owner, schema, classification) rather than open auto-create.
  - **Isolation tiers:** shared cluster for standard tenants, dedicated topics with stricter ACLs for sensitive tenants, and a dedicated cluster or Nxera hall placement for Government or FSI sovereignty requirements. Cost rises with each tier, so it is offered as a priced option.
  - **Observability:** per-tenant produce and consume rate, lag, throttle time and DLT counts, which also feed showback or chargeback so cost visibility is built in.
  - **Data protection:** encryption in transit and at rest, customer-managed keys where required, and retention aligned to PDPA and ISO 27001 data-handling policy.
- **Associate Director Lens:** I treat the event bus as a product with tiers, SLOs and a chargeback model. That moves quota conversations from ad hoc escalations to a published service catalog the tenant squads and sales can reference.
- **Vinod's Proof Point:** At Equinix I built the org-wide multi-tenant Kafka bus used across teams, and at MOH I designed classification-isolated namespaces on the GCC CStack, which is the same isolation-by-tier thinking applied to Kubernetes. I would apply the Equinix bus lessons directly and not claim a specific quota configuration.
- **Follow-Up Trap:** **Probing Q:** Quotas throttle a tenant who then complains about lag, so who owns that? - **Counter:** The tenant's quota is a published, agreed limit, and throttle-time metrics prove the cause. We offer a higher tier or a dedicated topic when their demand legitimately grows, so the conversation is about capacity and price, not blame.

### Q4.7: How do you tune Spring Kafka consumers for concurrency and offset commits without losing or double-processing usage events?
- **Executive Answer (30-Second Pitch):** I match listener concurrency to partition count, process records idempotently, and commit offsets only after the side effect is durable using manual acknowledgment. Auto-commit is off for billing consumers, because it can commit an offset before the work finishes and lose the record on a crash. Throughput is scaled by partitions and pods together, not by cranking threads past the partition count.
- **Architectural Breakdown & Trade-Offs:**
  - **Concurrency:** `ConcurrentKafkaListenerContainerFactory` concurrency creates consumer threads per pod. Total threads across pods beyond partition count sit idle, so the real ceiling is partitions.
  - **Ack modes:** `MANUAL_IMMEDIATE` commits right after `ack.acknowledge()`, while `BATCH` or `RECORD` commit after the listener returns. For billing I ack after the ledger transaction commits.
  - **Commit-after-effect gives at-least-once:** a crash after the DB commit but before the ack causes a redelivery, which the unique `eventId` constraint absorbs. That is why idempotency is mandatory, not optional.
  - **Poll tuning:** `max.poll.records` and `max.poll.interval.ms` must fit worst-case processing time, or the consumer is kicked from the group and the batch reprocessed, which causes rebalance storms.
  - **Batch listeners:** batch processing plus a bulk DB upsert raises throughput significantly, but a single bad record needs split-and-retry handling so it does not poison the batch.
  - **Pod lifecycle:** graceful shutdown must stop the container and commit before termination, and static membership (`group.instance.id`) plus cooperative sticky assignment reduces rebalance disruption during rolling deploys on Kubernetes.
- **Associate Director Lens:** I ship these defaults in a shared internal Spring Kafka starter, with a golden-path template and tests, so squads get correct offset handling without each team rediscovering it. I audit for auto-commit enabled on money topics as a standing platform check.
- **Vinod's Proof Point:** At Equinix I ran Kafka pipelines in a polyglot Java, Scala, Node.js and Python estate, and the billing path needed no-data-loss ordering. Modern Spring Kafka container APIs are an area where I am bridging from earlier Spring MVC and early Spring Boot experience, so I lean on the delivery semantics, which are framework-independent.
- **Follow-Up Trap:** **Probing Q:** You scaled to 50 pods but throughput did not move, so why? - **Counter:** The topic has fewer partitions than total consumer threads, so most threads are idle, or a slow downstream is the real bottleneck. I check the partition count, per-partition lag skew and processing latency before adding more pods.

### Q4.8: Walk me through Spring Kafka error handling: `DefaultErrorHandler`, backoff, dead-lettering and non-blocking retries. What do you standardise?
- **Executive Answer (30-Second Pitch):** I standardise a `DefaultErrorHandler` with bounded exponential backoff, a classified list of non-retryable exceptions, and a `DeadLetterPublishingRecoverer` that publishes to a DLT with diagnostic headers. Non-blocking `@RetryableTopic` is used only where reordering is acceptable. Deserialization errors are wrapped with `ErrorHandlingDeserializer` so they dead-letter immediately rather than looping.
- **Architectural Breakdown & Trade-Offs:**
  - **Classify exceptions:** validation, schema and business-rule errors are non-retryable and go straight to the DLT, while timeouts and optimistic-lock conflicts are retryable. Retrying a permanent error only wastes capacity and delays alerts.
  - **Backoff:** `ExponentialBackOff` with a maximum elapsed time, tuned below `max.poll.interval.ms`, otherwise the retry itself triggers a rebalance.
  - **Blocking handler preserves order:** the partition pauses until the record succeeds or is dead-lettered, which suits per-allocation billing ordering when retries are short.
  - **`@RetryableTopic`:** creates retry topics with delays and a DLT automatically, which keeps the main flow moving but can reorder records across retries. Use sequence numbers or a version check in the consumer if you adopt it.
  - **Recoverer behaviour:** by default the DLT record keeps the original partition mapping, so the DLT needs at least the same partition count or a custom destination resolver.
  - **Transactions in Spring:** `KafkaTransactionManager` with `read_committed` supports consume-process-produce atomicity, but it does not make a database write atomic with it, so the outbox remains the DB boundary solution.
  - **Testing:** `EmbeddedKafka` or Testcontainers for failure-path tests, including poison payloads, redelivery after crash and DLT replay.
- **Associate Director Lens:** I want one reviewed error-handling policy, a shared library and a test kit, plus a metric on DLT rate per service. Squads can override with an ADR, which keeps behaviour consistent while preserving autonomy for genuine exceptions.
- **Vinod's Proof Point:** My Equinix experience was the platform and pipeline side of Kafka, including the billing-path no-data-loss requirement and lag monitoring on the shared bus. Spring Kafka API specifics are a bridge area for me, and I would pair with a tech lead on API detail while owning the failure-handling policy.
- **Follow-Up Trap:** **Probing Q:** Your retry topics fixed throughput but customers see usage events applied out of order, so what now? - **Counter:** That is the known cost of non-blocking retries. I either move that consumer to blocking retries with short backoff or make the handler order-tolerant using a per-allocation sequence number and discard-stale logic.

### Q4.9: How do you run Kafka as a platform: lag SLOs, rebalances, capacity planning and incident response for billing-critical pipelines?
- **Executive Answer (30-Second Pitch):** I define SLOs for the pipeline, not the broker: end-to-end freshness (usage event to ledger within a target time), completeness (reconciliation of produced versus ledgered counts) and DLT triage time. Lag, rebalance rate, under-replicated partitions and throttling are the leading indicators that feed those SLOs. Capacity planning is driven by partition throughput, retention and tenant growth forecasts.
- **Architectural Breakdown & Trade-Offs:**
  - **Key broker signals:** under-replicated partitions, ISR shrink and expand rate, offline partitions, request latency, disk and network saturation, and controller health.
  - **Key consumer signals:** lag in records and in age, rebalance frequency, processing time per record, commit failures and DLT arrival rate.
  - **Reconciliation:** a scheduled job compares outbox rows, topic offsets, ledger rows and invoice totals per tenant and raises a discrepancy alert. This is the control that proves no data loss to Finance and auditors.
  - **Capacity and cost:** retention is sized to the longest realistic consumer outage plus replay need, with tiered storage for long audit retention. Over-partitioning costs memory and recovery time, under-partitioning caps parallelism.
  - **Operations model:** KRaft or managed Kafka reduces ZooKeeper operational burden, and rolling upgrades are tested with a canary cluster. A managed service trades control and data-residency flexibility for lower toil, which matters for a sovereign deployment.
  - **Incident response:** runbooks for ISR shrink, consumer lag spike, and schema or poison-pill storms, with blameless RCA feeding platform guardrails.
- **Associate Director Lens:** I would hold the platform team to published SLOs and an error budget, review pipeline reconciliation results with Finance and Product monthly, and decide build versus managed Kafka on total cost, sovereignty and team capacity rather than preference.
- **Vinod's Proof Point:** At Equinix I owned lag monitoring on the org-wide Kafka bus and a billing-path ingestion pipeline with no-data-loss and ordering guarantees, and ran billing and orders portal APIs at a 99.5% SLO. I am extending those operating habits to the RE:AI metering path.
- **Follow-Up Trap:** **Probing Q:** Lag is zero and the dashboards are green, yet Finance says tenant totals are off, so what did you miss? - **Counter:** Lag measures consumption, not correctness. Reconciliation across outbox, topic, ledger and invoice would catch dropped or double-counted events, so I add it as a first-class SLO and not as an afterthought.

### Q4.10: Where would you not use Kafka, and how would you roll out an event-driven platform across squads without creating a distributed mess?
- **Executive Answer (30-Second Pitch):** Kafka is right for high-volume, replayable, multi-consumer streams such as metering, audit and lifecycle events, and wrong for synchronous request and response, small low-volume workflows, or anything needing per-message routing and priority. I roll it out as a governed platform with a paved road: schema and ownership registry, reference implementation, and a short list of approved patterns. The risk to manage is organizational coupling through events, not just technology.
- **Architectural Breakdown & Trade-Offs:**
  - **Fit test:** need replay, fan-out to several consumers, high throughput, or durable audit trail means Kafka. Need immediate response, strict request correlation or complex queue semantics means REST, gRPC or a work queue.
  - **Event types:** distinguish facts (`GpuAllocationStopped`), which are durable domain events, from commands, which are better as explicit APIs. Mixing them creates hidden orchestration that nobody owns.
  - **Choreography versus orchestration:** choreography scales across teams but is hard to trace, so I use correlation ids and distributed tracing, and use an orchestrator or saga coordinator for long provisioning workflows such as cluster creation via Paragon.
  - **Control-plane integration:** state changes in the control plane are published through the outbox, and billing, audit, notifications and quota services consume them, so product squads stay decoupled from billing internals.
  - **Rollout plan:** start with metering and audit as the first two topics, publish the paved-road starter, run a pilot squad, then onboard others via the self-service topic request flow and review gates.
  - **Anti-patterns to ban:** shared mutable topics without an owner, consumers reading another team's database via events as a data contract hack, unbounded retention, and auto-created topics.
- **Associate Director Lens:** The AD job is to make the right thing the easy thing. I would measure adoption, cross-team incident count, schema breaking-change count and onboarding time for a new consumer, and use those to justify platform investment to the VP.
- **Vinod's Proof Point:** At Equinix I used Kafka decoupling with a strangler-fig approach to decompose a live monolith at 50,000 calls/sec, raising availability from 98% to 99.8% with zero downtime, and I built the org-wide multi-tenant Kafka event bus that eliminated a class of cross-team incidents. I also used Kafka in the distributed tracing and logging pipeline alongside Istio, Zipkin and Fluentd.
- **Follow-Up Trap:** **Probing Q:** Two squads now depend on each other's events and a change broke production, so how do you stop that happening again? - **Counter:** I make topic ownership and consumer registration mandatory, enforce compatibility in CI, and add consumer-driven contract tests for critical events. Then I review the incident in a blameless RCA and update the paved road so the guardrail is automatic.

