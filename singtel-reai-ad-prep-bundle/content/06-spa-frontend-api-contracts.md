---
id: module-06
number: "06"
title: "Modern SPA Frontend Architecture & API Contracts"
short_title: "SPA & API Contracts"
badge: "Architectural Oversight"
read_time: "16 min"
description: "Enterprise cloud portal SPAs, BFF vs API Gateway aggregation, OpenAPI contract-first versioning, OAuth2+PKCE/BFF token security, and modular monolith SPA vs micro-frontends."
---

## Executive Summary

| Capability | Core Architectural Standard | Singtel RE:AI Context | Vinod's Proof Point |
| :--- | :--- | :--- | :--- |
| **Enterprise Portal SPA** | React/TypeScript SPA with server-state caching, typed API clients generated from contracts, CSR behind login and SSR only for public pages | Self-service console for GPUaaS, MaaS, TaaS and IaaS: tenants launch GPU clusters, watch usage and download invoices | Owned Equinix billing/orders portal APIs (millions req/day) that portal UIs consumed |
| **BFF vs Gateway Aggregation** | Gateway does edge concerns (authN, rate limits, routing). BFF owns UI-shaped aggregation and session handling per client type | Portal needs one screen composed from Paragon orchestration, metering, billing and IAM services | Built API gateway provisioning via custom CRD and reconciliation at Equinix Metal |
| **Contract-First API Governance** | OpenAPI as source of truth, linted in CI, parallel versions, published deprecation windows, consumer-driven contract tests | Enterprise and partner clients integrate against GPU and billing APIs and cannot break on release day | Ran parallel API versions on billing/orders APIs at 99.5% SLO and checked Kafka schema compatibility org-wide |
| **SPA Security** | Authorization Code + PKCE, BFF holds tokens in HttpOnly cookies, strict CORS allow-list, CSP with nonces | Sovereign AI, PDPA, ISO 27001 and IM8 require tight session control and audit trails on a multi-tenant console | Validated 20+ IM8 controls and designed zero-trust EKS platform for 25+ government apps at MOH |
| **Multi-Squad Frontend Scaling** | Modular monolith SPA by default, micro-frontends only when independent deploy cadence is proven necessary | Several squads (compute, billing, model serving, admin) share one tenant console | Led teams up to 15, sat on Architecture Review Board, delivered Internal Developer Platform with tiered common libraries |

## Architecture & System Diagrams

```mermaid
flowchart LR
    U["Tenant User Browser"] --> CDN["CDN and Static Hosting"]
    U -->|"HTTPS with session cookie"| WAF["WAF and Edge"]
    subgraph SG1["Experience Tier"]
        SPA["React TypeScript SPA"]
        BFF["Portal BFF (session and aggregation)"]
    end
    CDN --> SPA
    WAF --> BFF
    BFF --> GW["API Gateway (rate limits and routing)"]
    subgraph SG2["Control Plane Services"]
        ORCH["Paragon Orchestration API"]
        METER["Metering and Usage API"]
        BILL["Billing and Invoice API"]
        IAM["Tenant and IAM API"]
    end
    GW -->|"OpenAPI v1 and v2"| ORCH
    GW --> METER
    GW --> BILL
    GW --> IAM
    BFF --> IDP["OIDC Identity Provider"]
    ORCH --> DP["GPU Data Plane (H100 and H200)"]
```
*The browser only ever talks to the CDN and the BFF, never directly to control plane services. The BFF aggregates UI-shaped payloads and the gateway enforces rate limits, routing and versioned OpenAPI contracts.*

```mermaid
sequenceDiagram
    participant B as Browser SPA
    participant F as BFF
    participant I as OIDC Provider
    participant A as Gateway and APIs
    B->>F: GET login
    F->>F: Generate state, code_verifier and code_challenge
    F-->>B: 302 redirect to authorize endpoint with code_challenge
    B->>I: Authenticate user with MFA
    I-->>B: 302 redirect to BFF callback with code and state
    B->>F: GET callback with code and state
    F->>I: Exchange code plus code_verifier for tokens
    I-->>F: Access token, refresh token and ID token
    F-->>B: Set-Cookie HttpOnly Secure SameSite session id
    B->>F: API call with session cookie and CSRF header
    F->>A: Forward request with access token
    A-->>F: JSON response
    F-->>B: UI-shaped JSON response
```
*Tokens stay server-side inside the BFF and the browser holds only an opaque HttpOnly session cookie. PKCE binds the authorization code to the client that started the flow, so an intercepted code is useless.*

## Associate Director Interview Q&As

### Q6.1: How would you architect the SPA for a multi-tenant GPU cloud customer portal, and how do you decide between SSR and CSR?
- **Executive Answer (30-Second Pitch):** The portal is an authenticated, highly interactive console, so a client-rendered React/TypeScript SPA is the right default. I would use SSR or static pre-rendering only for public marketing and docs pages where SEO and first paint matter. My job as AD is to fix the architectural guardrails (typed contracts, state boundaries, performance budgets) and let squads own the components.
- **Architectural Breakdown & Trade-Offs:**
  - CSR behind login: no SEO need, simpler hosting (static assets on CDN), but slower first load, so enforce bundle budgets and route-level code splitting.
  - SSR adds a Node runtime to operate, patch and scale. It earns its cost only for public pages or very slow client devices, not for a tenant dashboard.
  - State management: separate server state (cached API data via a query library with stale-while-revalidate) from UI state (local component state). Avoid one giant global store that couples squads.
  - Typed API clients generated from OpenAPI keep the UI honest against backend contracts and remove hand-written fetch code drift.
  - Real-time views (GPU job status, token usage) use polling with backoff or server-sent events, chosen against gateway connection limits and cost.
- **Associate Director Lens:** I set a shared design system, lint and TypeScript strict-mode baselines, and Web Vitals budgets as CI gates so that compute, billing and model-serving squads ship consistent UX without a central frontend bottleneck.
- **Vinod's Proof Point:** My frontend exposure is architectural oversight with Node.js/TypeScript familiarity. At Equinix I owned the billing/orders portal APIs (millions req/day, 99.5% SLO) that UIs consumed, so I approach the SPA from the contract and reliability side.
- **Follow-Up Trap:** **Probing Q:** Should we adopt Next.js with SSR everywhere for performance? - **Counter:** Only where the page is public or SEO-driven. For authenticated dashboards SSR adds server cost and complexity, and caching personalised tenant data at the edge is risky for data isolation.

### Q6.2: When do you introduce a Backend-for-Frontend versus letting the SPA call the API Gateway directly?
- **Executive Answer (30-Second Pitch):** The gateway handles cross-cutting edge concerns and stays client-agnostic. A BFF is justified when the UI needs aggregated, UI-shaped responses or when we want server-side session and token handling. For the RE:AI portal I would have one BFF owned by the portal squad, not a BFF per team.
- **Architectural Breakdown & Trade-Offs:**
  - Direct gateway calls: fewer moving parts and lower latency for simple screens, but the SPA makes chatty N+1 calls and leaks internal service topology.
  - BFF aggregation: one round trip composes Paragon job status, metering usage and billing balance for a dashboard, with partial-failure handling and field shaping.
  - BFF also owns the OIDC session, so tokens never reach the browser (see Q6.5).
  - Risk of the BFF becoming a second monolith or a dumping ground for business logic. Rule: BFF contains presentation orchestration only, domain rules stay in services.
  - Gateway aggregation plugins (GraphQL federation or composition at the gateway) centralize logic in a shared component with a single release train, which is a team-coupling cost.
- **Associate Director Lens:** I assign explicit ownership (the portal squad owns the BFF, the platform team owns the gateway), set an SLO for the BFF as its own tier and require timeouts, bulkheads and circuit breakers on every downstream call it fans out to.
- **Vinod's Proof Point:** At Equinix Metal I built API gateway provisioning using a custom CRD with reconciliation logic, so I know the gateway layer as a governed platform product. I also decomposed a live monolith at 50,000 calls/sec, which taught me to guard against re-creating a monolith in a new tier.
- **Follow-Up Trap:** **Probing Q:** Why not just use GraphQL and skip the BFF? - **Counter:** GraphQL solves the shaping problem but not session and token handling, and it adds query-cost and authorization-per-field governance. It can live inside the BFF, but the BFF still earns its place.

### Q6.3: How do you run contract-first API governance with OpenAPI across many squads, including parallel versioning and deprecation?
- **Executive Answer (30-Second Pitch):** The OpenAPI spec is the contract and is reviewed before code is written. We lint it in CI, generate server stubs and client SDKs from it, and break nothing within a major version. Breaking changes ship as a parallel version with a published deprecation window and usage telemetry that tells us when we can retire the old one.
- **Architectural Breakdown & Trade-Offs:**
  - Contract-first: spec merged via pull request with an API style guide linter (naming, pagination, error model, idempotency keys) and a breaking-change detector in CI.
  - Additive changes (new optional fields or endpoints) stay in the same version, while removals or semantic changes require a new major version served in parallel.
  - Versioning style: URL path versions (`/v1`, `/v2`) are explicit and gateway-routable, while header versioning is cleaner but harder to cache, debug and document.
  - Deprecation policy: announce date, add `Deprecation` and `Sunset` headers, publish a migration guide, track per-client traffic on old versions and escalate to account owners before shutdown.
  - Cost of parallel versions is double the test matrix and operations, so cap the supported majors at two and fund the sunset work explicitly.
- **Associate Director Lens:** I treat the API as a product with an owner, a changelog and a lifecycle. I secure squad buy-in by making the linter and breaking-change checks automatic gates, and I bring Sales and enterprise account managers into the deprecation communication plan.
- **Vinod's Proof Point:** At Equinix I owned the billing/orders portal APIs (millions req/day) and ran parallel API versions against a 99.5% SLO. I also built an org-wide Kafka bus with schema compatibility checks, the same compatibility discipline applied to events.
- **Follow-Up Trap:** **Probing Q:** An enterprise customer refuses to migrate off v1 before your sunset date. What do you do? - **Counter:** Use traffic data to engage them early, offer migration help or a compatibility shim, and escalate through commercial owners. Extend only with a dated, costed exception rather than keeping v1 open-ended.

### Q6.4: Walk me through OAuth2 Authorization Code with PKCE for the portal. Why PKCE, and what does it protect against?
- **Executive Answer (30-Second Pitch):** The implicit flow is deprecated. Public clients like SPAs use Authorization Code with PKCE, where the client creates a one-time code verifier, sends its hash (the challenge) on the authorize request and proves possession at the token exchange. An attacker who intercepts the authorization code cannot redeem it without the verifier.
- **Architectural Breakdown & Trade-Offs:**
  - Flow: redirect to the OIDC provider with `code_challenge` and `state`, user authenticates with MFA, provider redirects back with a code and the client exchanges code plus `code_verifier` for tokens.
  - `state` defends against CSRF on the callback and `nonce` binds the ID token to the session to stop replay.
  - Use the S256 challenge method only, and validate exact redirect URIs (no wildcards) on the identity provider.
  - Pure browser PKCE leaves tokens in browser memory, which XSS can read. A confidential BFF performing the same flow keeps tokens server-side (see Q6.5).
  - Short access token lifetimes with refresh token rotation and reuse detection limit the damage of leakage, at the cost of more token endpoint load.
- **Associate Director Lens:** I standardize one identity integration (OIDC provider, scopes, claims for tenant ID and roles) so every squad inherits it from a shared library rather than rolling its own, and I sign off on the threat model with Security before launch.
- **Vinod's Proof Point:** At MOH I was the architecture authority for a zero-trust EKS platform for 25+ government apps validated against 20+ IM8 controls, and I shipped a common-code library for auth, encryption and audit logging. That is the same standardize-the-security-path approach I would apply to portal identity.
- **Follow-Up Trap:** **Probing Q:** If PKCE is secure, why do you still need a BFF? - **Counter:** PKCE protects the code exchange, not the tokens afterwards. Any XSS in a pure SPA can steal tokens from memory or storage, whereas a BFF keeps them out of JavaScript entirely.

### Q6.5: Why must tokens never live in localStorage, and how does the BFF token-handler pattern fix that?
- **Executive Answer (30-Second Pitch):** localStorage is readable by any script on the page, so a single XSS or compromised third-party package exfiltrates long-lived credentials. In the BFF pattern the browser holds only an HttpOnly, Secure, SameSite session cookie and the BFF attaches the access token when calling downstream APIs.
- **Architectural Breakdown & Trade-Offs:**
  - localStorage and sessionStorage are accessible to JavaScript, so they offer no defence against XSS. In-memory tokens are better but are lost on refresh and still reachable by injected code.
  - BFF session: cookie with HttpOnly, Secure and SameSite=Lax or Strict, plus a CSRF token or custom header check on state-changing calls, because cookies are sent automatically.
  - The BFF stores tokens in a server-side session store (such as Redis) with idle and absolute timeouts, so the session store becomes a stateful, highly available dependency to operate.
  - Logout and revocation become simple: kill the server session and revoke the refresh token at the identity provider, which also supports audit evidence.
  - Trade-off: extra hop latency and a session store to scale, in exchange for far smaller blast radius, which is the right trade for a multi-tenant sovereign AI console.
- **Associate Director Lens:** I make this a non-negotiable security baseline in the portal ADR, backed by an automated check (dependency scanning, CSP reporting) and an evidence trail for ISO 27001 and IM8 audits, rather than leaving it to per-squad judgement.
- **Vinod's Proof Point:** At MOH I caught audit-failing control-mapping errors while validating against 20+ IM8 controls, which is why I insist on enforceable, evidenced controls rather than documented intent.
- **Follow-Up Trap:** **Probing Q:** Our partners embed the console in their own domain and need cross-site cookies. Does the BFF model break? - **Counter:** SameSite restrictions make it harder. I would put the BFF on a shared parent domain or use a token-exchange or partner-specific integration path instead of falling back to browser-stored tokens.

### Q6.6: How do you handle CORS and CSP, and who owns them across squads?
- **Executive Answer (30-Second Pitch):** CORS is a server-side relaxation of the same-origin policy and should be an explicit allow-list set at one place, ideally unnecessary because the SPA and BFF share an origin. CSP is the browser-enforced defence-in-depth against XSS. Both are centrally owned policy-as-code, not per-team tweaks.
- **Architectural Breakdown & Trade-Offs:**
  - Same-origin deployment (SPA and BFF behind one host with path routing) removes CORS entirely for the portal, which is the simplest and safest choice.
  - Where CORS is needed (public developer APIs), allow exact origins, never `*` with credentials, restrict methods and headers and cache preflights with `Access-Control-Max-Age`.
  - CSP: nonce-based `script-src`, no `unsafe-inline`, `frame-ancestors` to prevent clickjacking, `connect-src` limited to the BFF origin and report-only mode first to catch breakage.
  - Add supporting headers (HSTS, `X-Content-Type-Options`, Referrer-Policy) and Subresource Integrity for any third-party script, and keep third-party scripts to a minimum.
  - Trade-off: a strict CSP slows adoption of analytics widgets and marketing tags, so it needs a clear exception process.
- **Associate Director Lens:** Edge security headers are set once in the gateway or CDN layer and tested in CI, with CSP violation reports flowing to the SOC. Squads request exceptions through a lightweight review rather than editing headers themselves.
- **Vinod's Proof Point:** At MOH I built Backstage-based governance with OPA-gated self-service and a tiered common-code library, the same policy-as-code model I would use to enforce headers and origins across portal squads.
- **Follow-Up Trap:** **Probing Q:** A squad says CORS errors are blocking them, so can they just set the allowed origin to `*`? - **Counter:** No. A wildcard with credentials is invalid and a wildcard without them still exposes the API to any site. Fix the origin allow-list or route through the same-origin BFF.

### Q6.7: Modular monolith SPA or micro-frontends for four squads working on one tenant console? When is MFE overkill?
- **Executive Answer (30-Second Pitch):** I would start with a modular monolith SPA: one repository, one build and one deploy, with enforced module boundaries per squad. Micro-frontends solve an organisational problem (independent release cadence across many teams) and cost real runtime complexity, so they are overkill below roughly a dozen frontend engineers or without proven deploy contention.
- **Architectural Breakdown & Trade-Offs:**
  - Modular monolith: feature modules (compute, billing, model serving, admin) with lint-enforced import boundaries, a shared design system and one version of React and the router, giving consistent UX and a simple release.
  - Micro-frontends (module federation, iframes or web components): independent deploys and tech autonomy, but duplicated dependencies, larger bundles, version skew, harder shared state and auth, and a more complex test matrix.
  - Decision triggers for MFE: squads blocked on a shared release train, genuinely separate product lines, or acquired products with different stacks.
  - Mitigation path: design module boundaries and a contract between shell and modules now, so extracting a module to an MFE later is a refactor and not a rewrite.
  - Cost lens: each MFE adds a pipeline, monitoring and on-call surface, which must be weighed against the delivery speed it buys.
- **Associate Director Lens:** I decide using data (deploy frequency, lead time, merge conflicts per squad) and record the choice in an ADR with revisit criteria. Ownership of the shell, design system and platform tooling gets a named small team.
- **Vinod's Proof Point:** At Equinix I decomposed a live monolith at 50,000 calls/sec using strangler fig and Kafka decoupling (availability 98% to 99.8%, zero downtime), so I favour incremental decomposition driven by evidence rather than up-front fragmentation.
- **Follow-Up Trap:** **Probing Q:** Another VP wants micro-frontends because Netflix and Spotify use them. How do you respond? - **Counter:** Their scale and team count are different. I would show our deploy metrics, propose the modular monolith with clear seams and agree measurable triggers that would justify moving to MFE.

### Q6.8: How do you govern frontend observability and performance for a portal where tenants pay for GPU time?
- **Executive Answer (30-Second Pitch):** I treat the frontend as a production service with SLOs: Core Web Vitals, JavaScript error rate and API success rate as seen by real users. Real user monitoring is tied to backend traces by a shared trace ID, so a slow GPU cluster launch can be followed from click to control plane.
- **Architectural Breakdown & Trade-Offs:**
  - Real user monitoring captures LCP, INP, CLS, route-change timing and JS errors per release, segmented by tenant tier and region, while avoiding personal data to respect PDPA.
  - Propagate W3C `traceparent` from the browser through the BFF and gateway into OpenTelemetry traces, so frontend latency joins the same trace as Paragon and billing calls.
  - Performance budgets in CI (bundle size, Lighthouse thresholds) block regressions and are enforced per module in the monolith SPA.
  - Operational levers: CDN caching with content-hashed assets, code splitting, lazy loading of heavy charts and pagination or virtualisation for large GPU inventory tables.
  - Sampling and cost: full session replay is expensive and privacy-sensitive, so sample it and scrub fields, and keep error telemetry at 100%.
- **Associate Director Lens:** I put a frontend SLO and error budget on the same dashboard as backend SLOs so product and platform leaders see one picture, and I make release gating (canary, rollback) cover the frontend as well as the services.
- **Vinod's Proof Point:** At Equinix I adopted Istio and distributed tracing early (Zipkin, Fluentd, Kafka) and delivered a zero-code-change common logging framework across Java, Scala, Node.js and Python. Extending trace context to the browser is the same end-to-end observability idea.
- **Follow-Up Trap:** **Probing Q:** Backend p99 is within SLO but customers still say the console is slow. Where do you look? - **Counter:** At real user metrics and the BFF fan-out. Check client-side render cost, bundle size, waterfall of chained calls, CDN hit rate and whether a slow downstream dominates BFF aggregation latency.

### Q6.9: How do you stop backend and frontend squads breaking each other when APIs change, and what does contract testing add?
- **Executive Answer (30-Second Pitch):** I combine a contract-first OpenAPI spec with consumer-driven contract tests. The spec states the producer's promise and the contract tests record what each consumer, such as the BFF or the SPA, really depends on. Together they let a provider squad know before merge which consumers a change would break.
- **Architectural Breakdown & Trade-Offs:**
  - Spec-based checks in CI: lint plus automated breaking-change diff (removed fields, narrowed enums, changed types) against the last released spec.
  - Consumer-driven contracts (for example Pact style): consumers publish expectations, providers verify them in their pipeline, and a broker tracks which versions are compatible so deploys can check "can I deploy".
  - Mock servers generated from the spec let frontend squads build in parallel before the backend exists, shortening critical path.
  - Complement, not replace, a small set of end-to-end tests: contract tests are fast and stable, while end-to-end tests are slow and flaky and should cover only critical journeys such as launch cluster and view invoice.
  - Cost: contract tests need maintained ownership and a broker, which only pays off when more than a couple of consumers depend on an API.
- **Associate Director Lens:** I make passing contract verification a required merge and deploy gate for shared APIs and I measure outcomes (change failure rate, number of cross-squad integration incidents) to justify the tooling investment to leadership.
- **Vinod's Proof Point:** At Equinix I ran parallel API versions on billing/orders portal APIs and built an org-wide Kafka event bus with schema compatibility checks and lag monitoring, which removed a class of cross-team incidents. Contract testing is the same compatibility gate applied to REST consumers.
- **Follow-Up Trap:** **Probing Q:** Why add contract tests when we already have a thorough end-to-end suite? - **Counter:** End-to-end suites are slow, flaky and only tell you after integration. Contract tests give per-consumer, pre-merge feedback in minutes and let squads release independently.
