---
id: module-03
number: "03"
title: "Spring Boot 3.x in Production & Microservices"
short_title: "Spring Boot 3.x"
badge: "Bridge Priority"
read_time: "24 min"
description: "Auto-configuration & internal starters, IoC/AOP proxy pitfalls, JPA N+1 & HikariCP, K8s probes & graceful shutdown, Resilience4j, OAuth2/OIDC, Micrometer/OTel, and MVC+Loom vs WebFlux."
---

## Executive Summary

| Modern Construct | Java 5 Mental Model | Production / AD Impact | When to Mandate vs Avoid |
| :--- | :--- | :--- | :--- |
| **Auto-configuration + Starters** | Hand-written `applicationContext.xml` imported per project | Convention beats copy-paste. One internal starter gives every squad the same security, logging and metrics defaults | **Mandate** versioned internal starters with a BOM. **Avoid** starters that hide business logic or pull in heavy transitive dependencies |
| **IoC / AOP proxies (`@Transactional`, `@Retryable`)** | Spring 2.x XML `TransactionProxyFactoryBean` and J2EE interceptors | Cross-cutting concerns are centralised, but self-invocation and `private` methods silently bypass the proxy | **Mandate** transaction boundaries at the service layer. **Avoid** stacking many aspects with unclear ordering |
| **Spring Data JPA + Hibernate** | Hand-rolled DAOs over JDBC or iBATIS plus `DataSource` XML | N+1 queries and unbounded result sets are the top cause of latency incidents in CRUD-heavy control planes | **Mandate** query-count tests and keyset pagination on large tables. **Avoid** `EAGER` fetch and entity exposure over REST |
| **HikariCP pool** | Commons DBCP / C3P0 tuned by folklore | The pool size is the real concurrency limit of the service. Wrong sizing turns a slow DB into a full outage | **Mandate** explicit pool limits per service and a DB-side connection budget. **Avoid** "bigger pool" as a fix |
| **Actuator probes + graceful shutdown** | WAR on Tomcat, drain by hand before a restart | Correct liveness and readiness semantics mean zero-downtime rollouts on Kubernetes and no restart storms | **Mandate** separate liveness and readiness groups. **Avoid** dependency checks inside liveness |
| **Resilience4j** | `try/catch` plus hand-rolled retry loops and thread pools | Bulkheads and breakers contain a failing dependency (billing, IAM, GPU inventory) before it cascades | **Mandate** timeouts on every remote call. **Avoid** retries on non-idempotent writes |
| **Spring Security OAuth2 / OIDC / JWT** | Acegi Security with session cookies and container realms | Stateless tokens carry tenant identity across services, which is the base for PDPA audit trails and tenant isolation | **Mandate** central IdP, short-lived tokens and tenant claim validation. **Avoid** custom token formats |
| **Micrometer + OpenTelemetry** | Log4j files, `grep` and JMX beans | One telemetry contract for metrics, traces and logs gives SLO dashboards and fast RCA across squads | **Mandate** trace-id in every log line and low-cardinality tags. **Avoid** tenant ID as a metric tag on unbounded sets |
| **MVC + virtual threads vs WebFlux** | Thread-per-request servlet model versus NIO callbacks | Virtual threads keep the simple blocking model at high concurrency, so the hiring and debugging cost stays low | **Mandate** MVC + Loom as the default. **Avoid** WebFlux unless streaming or backpressure is a hard requirement |

> [!IMPORTANT]
> Interview framing for Module 03: Vinod used Spring MVC and early Spring Boot hands-on. Lead with **governance and failure-mode thinking** (starters, probes, pool budgets, tenant context), then use the **Java 5 / Classic Bridge** to show the mental model carried over.

## Architecture & System Diagrams

```mermaid
flowchart TD
    C["Client or API Gateway"] --> SEC["Spring Security filter chain (OIDC JWT validation and tenant claim)"]
    SEC --> CTRL["REST Controller (virtual thread per request)"]
    CTRL --> AOP["AOP proxy chain (Transactional, Retry, Metrics)"]
    AOP --> R4J["Resilience4j (TimeLimiter, Bulkhead, CircuitBreaker)"]
    R4J --> SVC["Service logic (quota reservation, GPU inventory)"]
    SVC --> POOL["HikariCP (bounded pool and connection timeout)"]
    POOL --> JPA["Spring Data JPA and Hibernate (optimistic lock version column)"]
    JPA --> DB[("PostgreSQL primary and read replica")]
    SVC --> KAFKA["Spring Kafka producer (outbox relay for metering events)"]
    OTEL["Micrometer and OpenTelemetry (trace id, metrics, structured logs)"] -.->|"spans on every hop"| SEC
    OTEL -.-> AOP
    OTEL -.-> POOL
```

*A request in an RE:AI control-plane service crosses security, AOP proxies, resilience guards, the connection pool and JPA, with OTel spans on every hop. Each layer is a place where a platform team can enforce a standard through an internal starter.*

```mermaid
flowchart TD
    START["New Spring service on RE:AI platform"] --> Q1{"Mostly blocking I/O such as JDBC, REST calls, Kafka produce?"}
    Q1 -->|"Yes"| Q2{"Need server push streaming or backpressure across many long-lived connections?"}
    Q1 -->|"No, event stream pipeline"| WF["Spring WebFlux with Reactor"]
    Q2 -->|"No"| MVC["Spring MVC with virtual threads (Java 21)"]
    Q2 -->|"Yes"| Q3{"Team already fluent in reactive and end-to-end non-blocking drivers available?"}
    Q3 -->|"Yes"| WF
    Q3 -->|"No"| MVC2["MVC with virtual threads plus SSE or a dedicated streaming gateway"]
    MVC --> GUARD["Guardrails: bounded pool, avoid synchronized pinning, limit concurrency with a semaphore"]
    MVC2 --> GUARD
    WF --> GUARD2["Guardrails: no blocking calls on event loop, BlockHound in tests, reactive tracing context"]
```

*Default to MVC with virtual threads because it keeps stack traces, debugging and hiring simple. Choose WebFlux only for streaming or backpressure needs and only when the team and drivers are ready.*

## Associate Director Interview Q&As

### Q3.1: How does Spring Boot auto-configuration work under the hood, and how would you govern internal starters across many RE:AI squads?
- **Executive Answer (30-Second Pitch):** Boot scans `AutoConfiguration.imports` on the classpath and registers `@AutoConfiguration` classes guarded by `@ConditionalOnClass`, `@ConditionalOnMissingBean` and `@ConditionalOnProperty`. Starters are just curated dependency sets plus those configs. I would treat internal starters as a **versioned product** with an owner, a BOM, a compatibility matrix and a deprecation policy.
- **Architectural Breakdown & Trade-Offs:**
  - Back-off semantics: every auto-config bean uses `@ConditionalOnMissingBean`, so a squad can override a default without forking the starter. Use `--debug` or the conditions report to see why a bean was or was not created.
  - Split into thin starters (`reai-starter-security`, `reai-starter-observability`, `reai-starter-datasource`) rather than one fat starter. Fat starters couple unrelated upgrades and drag in transitive dependencies.
  - Version with a platform BOM and semantic versioning. Run a contract test suite and a canary service against each release before squads are told to upgrade.
  - Trade-off: central defaults give consistency and faster audits (IM8, ISO 27001), but too much magic hurts debuggability. Document every property and expose a kill-switch property per feature.
- **Associate Director Lens:** Run a small platform team that owns the starters, publishes upgrade windows, and measures adoption. Use an inner-source contribution model with ADR review so squads can propose changes without bypassing governance.
- **Vinod's Proof Point:** At MOH NAD I built a tiered common-code library (auth, encryption SDK, audit logging) behind a Backstage IDP with OPA-gated self-service, and at Equinix I delivered a zero-code-change common logging framework across Java, Scala, Node.js and Python. Both are the same pattern as an internal Spring starter.
- **Java 5 / Classic Bridge:** Auto-configuration is the automated version of the shared `applicationContext-common.xml` that every Spring 2.x project imported, except it backs off when you define your own bean.
- **Follow-Up Trap:** **Probing Q:** A starter upgrade broke 12 services at once, how do you prevent it? - **Counter:** Staged rollout with a canary consumer, contract tests per starter, a BOM that squads adopt on a schedule, and deprecation warnings one minor release before removal.

### Q3.2: Explain IoC and AOP proxies in Spring, and why does `@Transactional` fail on self-invocation?
- **Executive Answer (30-Second Pitch):** The container builds beans and wraps those with cross-cutting advice in a proxy (JDK dynamic proxy or CGLIB subclass). A call from inside the same object uses `this`, not the proxy, so the transaction advice never runs. The fix is design, not a hack: move the method to another bean or restructure the transaction boundary.
- **Architectural Breakdown & Trade-Offs:**
  - Proxy limits: `private`, `final` and self-invoked methods are not advised, and `@Transactional` on a non-public method is ignored by default proxy mode.
  - Options: split into a separate collaborator bean (preferred), inject self through `ObjectProvider`, or use AspectJ weaving (heavier build and ops cost).
  - Boundary rule: put `@Transactional` on service-layer use cases, keep transactions short, never span a remote call (billing, IAM) inside a DB transaction.
  - Pitfalls: checked exceptions do not roll back by default, `REQUIRES_NEW` can exhaust the pool, and aspect ordering changes behaviour when Retry wraps Transaction versus the reverse.
- **Associate Director Lens:** Encode the rule in review checklists and ArchUnit tests (for example, no `@Transactional` on controllers) so it is enforced by the build and not by tribal knowledge across squads.
- **Vinod's Proof Point:** I used Spring MVC at Juniper (OpenStack-based private cloud test platform) and Spring Boot at NITYO for a monolith-to-microservices migration. My strength is the failure-mode and boundary thinking, which is adjacent to the modern API details.
- **Java 5 / Classic Bridge:** This is the same proxy mechanism as Spring 2.x `TransactionProxyFactoryBean` and EJB container interceptors: the container wraps the bean, so calls that bypass the wrapper bypass the behaviour.
- **Follow-Up Trap:** **Probing Q:** The method is `public` and still not transactional, why? - **Counter:** It is called from within the same class, or the bean was created with `new`, or the exception type does not trigger rollback. Verify with transaction debug logging.

### Q3.3: How do you detect and fix the JPA N+1 problem, and how do you guard against it at scale?
- **Executive Answer (30-Second Pitch):** N+1 means one query for the parent list and N lazy loads for children, which is invisible in dev and fatal under load. I detect it with query-count assertions and Hibernate statistics, and fix it with fetch joins, `@EntityGraph`, batch fetching or DTO projections. The governance piece is a CI gate on query counts.
- **Architectural Breakdown & Trade-Offs:**
  - Fixes: `JOIN FETCH` or `@EntityGraph` for known access paths, `hibernate.default_batch_fetch_size` for general relief, and interface or record projections for read-only list screens.
  - Fetch joins on multiple collections cause Cartesian products and in-memory pagination warnings. Prefer two queries or batch fetching for collections.
  - Never use `EAGER` as a global fix. It moves the cost into every query, including ones that do not need the data.
  - Detect with Hibernate statistics, `datasource-proxy` or Testcontainers tests that assert a maximum statement count per endpoint.
- **Associate Director Lens:** Make query budgets part of the Definition of Done for any endpoint on a hot tenant-facing path, and review slow-query dashboards in the weekly ops review across squads.
- **Vinod's Proof Point:** At NITYO I did Postgres query tuning that made APIs about 10 percent faster, and at Equinix I owned billing and orders portal APIs at millions of requests per day with a 99.5% SLO, where data access discipline was part of hitting the SLO.
- **Java 5 / Classic Bridge:** It is the old Hibernate 3 lazy-loading trap behind `OpenSessionInViewFilter`, or the classic loop that runs a JDBC query per row, with the ORM now hiding that loop.
- **Follow-Up Trap:** **Probing Q:** Why not just set everything to EAGER? - **Counter:** It trades N+1 for over-fetching on every read, inflates memory and join cost, and still does not fix collection fetches issued through JPQL queries.

### Q3.4: How do you size HikariCP, and when would you introduce read/write splitting?
- **Executive Answer (30-Second Pitch):** The pool is the real concurrency limit of a Spring service, so I size it from the database connection budget divided across replicas, not from request rate. Small pools with a short `connectionTimeout` fail fast and protect Postgres. Read/write splitting comes only after query tuning and caching, with explicit handling of replica lag.
- **Architectural Breakdown & Trade-Offs:**
  - Sizing: start small (about 10 per pod), compute `pods x maxPoolSize` against the Postgres `max_connections` budget, and put PgBouncer in front when pod counts grow through autoscaling.
  - Fail fast: set `connectionTimeout`, `maxLifetime` below the DB or proxy idle cut-off, and alert on pool pending threads and acquisition time from Micrometer.
  - Read/write split: `AbstractRoutingDataSource` or a read-only transaction routing flag sends `@Transactional(readOnly = true)` to the replica. Reads that need read-your-writes must stay on the primary.
  - Trade-offs: replicas add lag, failover complexity and cost. Use them for reporting, usage dashboards and billing exports, not for quota checks.
- **Associate Director Lens:** Treat the connection budget as a shared platform resource with an allocation per squad, published in a capacity sheet and enforced in the datasource starter defaults.
- **Vinod's Proof Point:** At Equinix I owned billing and orders portal APIs at millions of requests per day with a 99.5% SLO and did Postgres query tuning at NITYO, so database-side limits were part of the reliability picture. I have not run Hikari tuning as a dedicated discipline, so I frame it as adjacent experience.
- **Java 5 / Classic Bridge:** Hikari replaces Commons DBCP or C3P0 configured in XML. The principle is the same bounded `DataSource` from J2EE, only faster and with better metrics.
- **Follow-Up Trap:** **Probing Q:** Latency is rising, so do you raise the pool size? - **Counter:** No, first check for slow queries and lock waits. A bigger pool pushes more concurrent load into an already saturated DB and makes the incident worse.

### Q3.5: How do you design pagination for large tables such as usage and billing records?
- **Executive Answer (30-Second Pitch):** Offset pagination degrades linearly because the DB still scans skipped rows, and results shift while data is inserted. For large, append-heavy tables like GPU-hour usage records I use keyset (cursor) pagination on an indexed, stable sort key, with opaque cursors in the API contract.
- **Architectural Breakdown & Trade-Offs:**
  - Keyset: query with `WHERE (created_at, id) < (:ts, :id) ORDER BY created_at DESC, id DESC LIMIT n` backed by a composite index. Spring Data `ScrollPosition` supports this style.
  - Offset is acceptable only for small admin tables where users need random page jumps. Cap page size and reject deep offsets.
  - Avoid `Page` with a count query on huge tables. Use `Slice` or an approximate count to avoid an expensive `COUNT(*)`.
  - Never fetch a collection with `JOIN FETCH` plus pagination, because Hibernate paginates in memory. Page the parent IDs first, then load children.
- **Associate Director Lens:** Put the cursor contract in the API governance standard (OpenAPI, max page size, deprecation rules) so every squad paginates the same way and clients do not break.
- **Vinod's Proof Point:** At Equinix I owned billing and orders portal APIs with parallel API versions and millions of requests per day, and built a billing-path log ingestion pipeline with ordering and no-data-loss guarantees. Stable ordering of billing-relevant data is a concern I have lived with.
- **Java 5 / Classic Bridge:** This replaces the classic `setFirstResult` and `setMaxResults` or `ROWNUM` paging in Hibernate and Oracle DAOs, with a better scaling story.
- **Follow-Up Trap:** **Probing Q:** The product team needs jump-to-page-50 in a UI, what then? - **Counter:** Offer search and filters to narrow the set first, keep offset on a bounded view, and keep keyset for exports and APIs consumed by machines.

### Q3.6: Optimistic versus pessimistic locking: how would you prevent GPU quota over-allocation in a multi-tenant control plane?
- **Executive Answer (30-Second Pitch):** For tenant quota reservations, I default to optimistic locking with a `@Version` column and bounded retry, because conflicts are rare and it holds no DB locks across requests. I use pessimistic `SELECT ... FOR UPDATE` only on a genuinely hot row, such as a shared capacity pool, with a short lock timeout. Metering events leave via a transactional outbox, not a dual write.
- **Architectural Breakdown & Trade-Offs:**
  - Optimistic: `@Version` plus `OptimisticLockException` handling and idempotent retry. Good for low-contention per-tenant quota rows and read-heavy flows.
  - Pessimistic: `@Lock(PESSIMISTIC_WRITE)` serialises writers on a hot GPU pool row. It is simpler to reason about but risks deadlocks, pool exhaustion and throughput caps. Always set a lock timeout.
  - Alternative: a conditional atomic update (`UPDATE ... SET used = used + :n WHERE used + :n <= limit`) removes the read-modify-write race and is often the cleanest answer.
  - Spring Kafka touchpoint: write the reservation and an outbox row in one transaction, then relay to Kafka with idempotent producer settings. This avoids a lost or phantom billing event.
- **Associate Director Lens:** Define reservation invariants (never over-allocate, always release on timeout, auditable per tenant) as a platform contract, and review concurrency tests before any squad ships a quota path.
- **Vinod's Proof Point:** At Juniper I built a device farm scheduler with reservation queues, priority allocation and timeout release, which maps closely to GPU quota and reservation logic. At Equinix I built a billing-path pipeline with ordering and no-data-loss guarantees.
- **Java 5 / Classic Bridge:** Optimistic locking is the Hibernate 3 `<version>` column, and pessimistic locking is the `SELECT FOR UPDATE` that EJB entity beans did through the container.
- **Follow-Up Trap:** **Probing Q:** Optimistic retries explode under a launch-day burst, what do you do? - **Counter:** Switch the hot path to an atomic conditional update or a per-pool queue, add jittered backoff, and shed load at the gateway instead of retrying forever.

### Q3.7: How do you make a Spring Boot service Kubernetes-ready: probes, graceful shutdown and externalized config?
- **Executive Answer (30-Second Pitch):** Liveness answers "should the kubelet restart me" and must be cheap and internal. Readiness answers "should traffic reach me" and may reflect dependencies and warm-up. With `server.shutdown=graceful`, a `preStop` delay and a termination grace period longer than the drain timeout, rollouts are zero-downtime. Config and secrets come from ConfigMaps, Secrets and Vault, never from the image.
- **Architectural Breakdown & Trade-Offs:**
  - Probes: enable `management.endpoint.health.probes.enabled`, use `/actuator/health/liveness` and `/actuator/health/readiness` and a `startupProbe` for slow JVM boot. Do not put DB or downstream checks in liveness, or a database blip restarts every pod.
  - Graceful shutdown: set `spring.lifecycle.timeout-per-shutdown-phase`, a short `preStop` sleep so endpoints deregister first, and `terminationGracePeriodSeconds` above both. Drain Kafka consumers and in-flight transactions.
  - Config: ConfigMaps for non-secrets, Vault via Agent injector or Secrets Store CSI for secrets, and `spring.config.import` for layered config. Rotate secrets without a rebuild.
  - Trade-offs: aggressive readiness gates reduce bad traffic but can cause full-fleet unavailability when a shared dependency flaps. Keep the Actuator port on an internal management port, not public.
- **Associate Director Lens:** Ship these probe, shutdown and resource defaults inside the internal starter and Helm chart template so all squads get them, and track rollout failure rate and restart counts as a platform SLO.
- **Vinod's Proof Point:** At MOH NAD I was sole architecture authority for a zero-trust EKS platform serving 25+ government apps, and at Equinix I built Kubernetes cluster provisioning with Cluster API and Crossplane. Kubernetes operations are a strength, and Spring Boot probe wiring is the bridge.
- **Java 5 / Classic Bridge:** The WAR on Tomcat behind a hardware load balancer needed manual drain scripts and a ping JSP. Readiness and liveness are that same health-check idea made standard, with the kubelet as the load balancer.
- **Follow-Up Trap:** **Probing Q:** Pods return 502 during every deploy, where do you look? - **Counter:** Check the preStop delay against endpoint removal, graceful shutdown settings and the termination grace period, then readiness flipping to refuse traffic before shutdown starts.

### Q3.8: How do you apply Resilience4j (circuit breakers, bulkheads, rate limiters) in a platform that depends on billing, IAM and GPU inventory services?
- **Executive Answer (30-Second Pitch):** Every remote call gets a timeout first, then a bulkhead to cap concurrency, a circuit breaker to stop hammering a failing dependency, and retries only on idempotent calls with jittered backoff. Rate limiters protect shared services and enforce tenant fairness. Each decorator needs a defined fallback and a metric, or it hides failures.
- **Architectural Breakdown & Trade-Offs:**
  - Order of decorators matters: Retry wraps CircuitBreaker wraps RateLimiter wraps TimeLimiter wraps Bulkhead in the default aspect order. Be explicit and test it.
  - Bulkheads: use semaphore bulkheads with virtual threads, and thread-pool bulkheads where isolation of blocking pools is needed. Give critical paths (quota check) separate limits from non-critical ones (usage reports).
  - Retries are dangerous on non-idempotent writes such as provisioning or billing. Require an idempotency key before enabling retry.
  - Fallbacks must be safe: return cached data or a clear error, never a silent success on a payment or quota path. Expose breaker state through Micrometer and Actuator.
- **Associate Director Lens:** Provide shared resilience defaults in the starter, set per-dependency SLOs with the owning team, and review breaker-open incidents in blameless RCAs to catch retry storms and misconfigured timeouts.
- **Vinod's Proof Point:** At Equinix I decomposed a live monolith at 50,000 calls per second using the strangler fig pattern with Kafka decoupling, raising availability from 98% to 99.8% with zero downtime. That was resilience through decoupling, and Resilience4j is the in-process complement.
- **Java 5 / Classic Bridge:** This replaces hand-written `try/catch` retry loops and custom `ThreadPoolExecutor` isolation. Circuit breakers have no Java 5 equivalent, so I explain them as an automatic "stop calling the broken backend" switch.
- **Follow-Up Trap:** **Probing Q:** The breaker never opens and the service still collapses, why? - **Counter:** Probably there are no timeouts, so slow calls pile up before failure counting. Add a time limiter, count slow calls as failures and cap concurrency with a bulkhead.

### Q3.9: How do you secure services with Spring Security OAuth2/OIDC/JWT and propagate multi-tenant context?
- **Executive Answer (30-Second Pitch):** Services act as stateless OAuth2 resource servers validating JWTs from a central OIDC IdP, with the tenant and roles carried as claims. A filter maps the tenant claim into a request-scoped context, and that context is propagated on outbound calls and Kafka headers. Authorization is enforced at method level and audited per tenant.
- **Architectural Breakdown & Trade-Offs:**
  - Resource server: `spring-boot-starter-oauth2-resource-server` with issuer URI, JWKS caching, audience validation and short token lifetimes. Use a custom `JwtAuthenticationConverter` for tenant and role mapping.
  - Tenant context: derive tenant from the verified token only, never from a header or path alone. Store it in `SecurityContext` and a `ScopedValue` or `ThreadLocal`, and note virtual threads need careful propagation and cleanup.
  - Service-to-service: client-credentials with scoped tokens, or token exchange to preserve the user and tenant identity. Pair with mTLS and SPIFFE identities at the mesh layer.
  - Trade-offs: self-contained JWTs are fast but hard to revoke, so keep them short-lived and use introspection for high-risk operations. Log tenant ID and subject for PDPA and ISO 27001 audit trails.
- **Associate Director Lens:** Own the standard once in a security starter and gate it in CI with security tests, so squads cannot invent their own auth, and review tenant-isolation tests as a release criterion for sovereign-AI customers.
- **Vinod's Proof Point:** At MOH NAD I implemented SPIFFE/SPIRE with IRSA and Pod Identity, validated against 20+ IM8 controls, and caught audit-failing control-mapping errors, and the tiered common-code library included auth. My Spring Security 6 API detail is a bridge area, while the identity architecture is a strength.
- **Java 5 / Classic Bridge:** This is Acegi Security or container realms with session cookies, now stateless. The filter chain is the old servlet filter chain with the same principle, and JWT claims replace the server-side session as the carrier of identity.
- **Follow-Up Trap:** **Probing Q:** How do you stop one tenant reading another tenant's data if a developer forgets a filter? - **Counter:** Enforce at the data layer too, using a Hibernate filter or Postgres row-level security keyed on the tenant from the token, plus automated cross-tenant tests in CI.

### Q3.10: How do you build observability with Micrometer and OpenTelemetry across Spring services and Kafka?
- **Executive Answer (30-Second Pitch):** Micrometer is the metrics facade, and Spring Boot 3 Observation API produces traces and metrics from one instrumentation, exported over OTLP to the platform's collector. I standardise trace-id and span-id in structured JSON logs, propagate context through HTTP and Kafka headers, and define SLO dashboards on RED metrics per service.
- **Architectural Breakdown & Trade-Offs:**
  - Setup: `micrometer-tracing-bridge-otel` plus an OTLP exporter, `management.tracing.sampling.probability` tuned per environment, and tail sampling at the collector for errors and slow traces.
  - Cardinality: tags like tenant ID or request path with IDs explode time-series cost. Use bounded tags on metrics and put tenant ID in traces and logs instead.
  - Kafka: enable observation on `KafkaTemplate` and listener containers so the trace continues across producer and consumer, which is essential for metering pipeline RCA.
  - Trade-offs: 100 percent tracing is costly, but head-sampling too low hides rare failures. Pool, breaker and JVM metrics should be on by default through the starter.
- **Associate Director Lens:** Mandate one telemetry contract (names, tags, log format) in the starter, tie dashboards and alerts to service SLOs, and make "no trace-id, no merge" a standard for new services.
- **Vinod's Proof Point:** At Equinix I was an early adopter of Istio with distributed tracing (Zipkin, Fluentd, Kafka) and built a zero-code-change common logging framework across Java, Scala, Node.js and Python. I also built multi-tenant Kafka lag monitoring.
- **Java 5 / Classic Bridge:** It replaces Log4j files with `grep` and JMX beans. The leap is a trace-id that follows the request across services, which is like a correlation ID in a log pattern, now standardised and automatic.
- **Follow-Up Trap:** **Probing Q:** The Prometheus bill and memory doubled after a release, what happened? - **Counter:** Likely a high-cardinality tag such as tenant or URL ID. Fix the tag set, use meter filters to enforce limits and add a CI check on new metric dimensions.

### Q3.11: Spring MVC with virtual threads or WebFlux: what is your decision framework for new RE:AI services?
- **Executive Answer (30-Second Pitch):** My default is Spring MVC on Java 21 virtual threads (`spring.threads.virtual.enabled=true`) because most control-plane work is blocking I/O such as JDBC, REST and Kafka produce, and it keeps simple code, stack traces and hiring. I choose WebFlux only for streaming, SSE, or backpressure-heavy pipelines where the team and drivers are end-to-end reactive.
- **Architectural Breakdown & Trade-Offs:**
  - MVC plus Loom: thread-per-request code scales to many concurrent blocked calls. The limit moves to downstream resources, so keep the Hikari pool, bulkheads and semaphores to prevent a flood of virtual threads overwhelming Postgres.
  - Pinning risk: `synchronized` blocks around blocking I/O can pin carrier threads on Java 21, so audit libraries and prefer `ReentrantLock`. Watch JFR pinned-thread events.
  - WebFlux fit: LLM token streaming gateways, SSE fan-out and Kafka stream processing with Reactor Kafka. The costs are a steeper learning curve, harder debugging, lost thread-local context and the need for a non-blocking driver everywhere.
  - Spring Kafka listeners: set container concurrency by partition count and consider virtual-thread executors for blocking handlers. Keep ordering by partition key for metering events.
- **Associate Director Lens:** Publish a one-page decision record (ADR) so squads do not pick WebFlux for fashion. Weigh team skill, on-call debuggability, hiring pool and benchmarked need, and revisit after load tests, not opinions.
- **Vinod's Proof Point:** At Equinix I ran APIs at millions of requests per day and decomposed a monolith at 50,000 calls per second with Kafka decoupling, so I reason from measured concurrency and failure modes. My hands-on Loom and Reactor coding is a bridge area, so I frame it as architecture and governance.
- **Java 5 / Classic Bridge:** Virtual threads bring back the Java 5 and servlet-era thread-per-request model that was simple to debug, but without the cost of platform threads. WebFlux is closer to NIO selectors and callbacks, which were powerful but harder to maintain.
- **Follow-Up Trap:** **Probing Q:** We enabled virtual threads and the database fell over, why? - **Counter:** Concurrency was no longer bounded by the thread pool, so unbounded requests hit the DB. Add explicit bulkheads, a bounded Hikari pool, load shedding and gateway rate limits.

