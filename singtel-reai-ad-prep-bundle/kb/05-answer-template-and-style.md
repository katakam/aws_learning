# Strict Answer Template & Site UX Specification

## Per-Question Format (Mandatory)
Every Q&A in Modules 01–07 MUST follow this exact structure:

### Q[X.Y]: [Realistic Interview Question]
- **Executive Answer (30-Second Pitch):** 2–3 crisp sentences an Associate Director says first to signal clarity and seniority.
- **Architectural Breakdown & Trade-Offs:** Concise bullet points covering mechanics, failure modes, and "when to use X vs Y".
- **Associate Director Lens:** How you govern this across multiple teams (standards, guardrails, team structure, cost/risk, or metrics).
- **Vinod's Proof Point:** 1–2 sentences anchoring the answer to a real achievement from `kb/02-candidate-profile-vinod.md`.
- **Java 5 / Classic Bridge *(Modules 02 & 03 only)*:** 1–2 sentences mapping the modern concept to classic Java 5 / Spring / enterprise patterns.
- **Follow-Up Trap:** One likely probing follow-up question the interviewer might ask + 1-line crisp counter.

## STAR Story Format (Module 08)
- **Scenario / Prompt**
- **S/T (Context & Stakes)** — 2 lines max
- **A (AD-Level Actions)** — 3–4 bullets emphasizing leadership through leads, trade-offs, and stakeholder alignment
- **R (Measurable Result)** — concrete numbers from CV
- **Singtel RE:AI Transferability** — 1 line tying it to RE:AI

## GitHub Pages UX & Styling
- Clean, fast-scanning documentation layout matching `katakam.github.io/sap-c02/workday-integration-book/`.
- Left sidebar with module links + on-page table of contents.
- Collapsible `<details>` or accordion cards for Q&As so Vinod can self-test (see question first, click to reveal answer).
- Client-side quick search/filter across questions.
- Mermaid.js enabled for all architecture/sequence diagrams.
- Print / mobile-friendly typography for last-minute phone revision.
