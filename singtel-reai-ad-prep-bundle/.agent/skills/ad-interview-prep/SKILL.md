---
name: ad-interview-prep
description: Generates Associate Director-level interview Q&A modules from a JD and candidate KB, maps candidate proof points and Java 5->21 conceptual bridges, and publishes a static GitHub Pages study site.
---

# Skill: Associate Director Interview Prep Generator

## Purpose
Transform `kb/01-jd-singtel-reai-ad.md`, `kb/02-candidate-profile-vinod.md`, `kb/03-singtel-reai-domain-context.md`, and `kb/04-topic-blueprint-and-gaps.md` into a comprehensive, fast-scanning interview preparation knowledge base deployed on GitHub Pages.

## Execution Steps
1. **Ingest KB:** Read all files in `kb/` before generating any content.
2. **Respect the Blueprint:** Generate one dedicated module/page per track in `kb/04-topic-blueprint-and-gaps.md`:
   - Module 01: Singtel RE:AI Platform & GPU/AI Private Cloud Architecture
   - Module 02: Modern Java (Java 5 -> Java 21+ Architectural Bridge)
   - Module 03: Spring Boot in Production & Microservices
   - Module 04: Event-Driven Architecture & Kafka at Scale
   - Module 05: Kubernetes, Private Cloud & GPU Scheduling
   - Module 06: Modern SPA Frontend Architecture & API Contracts
   - Module 07: CI/CD, Observability, Security, Compliance & SRE
   - Module 08: Associate Director Leadership, Multi-Team Delivery & Stakeholder Scenarios (STAR)
   - Module 09: Rapid-Fire Cheat Sheet & Questions to Ask Interviewers
3. **Apply Strict Answer Format:** Follow `kb/05-answer-template-and-style.md` for every single question.
4. **Build Static Site:**
   - Reuse the project's existing GitHub Pages structure/theme (or match the clean book/sidebar layout of `katakam.github.io/sap-c02/workday-integration-book/`).
   - Include: sidebar navigation, search/filter or collapsible Q&A cards, dark/light readability, Mermaid.js diagram rendering, and a "10-Minute Pre-Interview Cheat Sheet" landing view.
5. **Quality Gate:**
   - Check that every JD requirement in `kb/01-jd-singtel-reai-ad.md` is covered by at least 2 targeted Q&As.
   - Verify no placeholder text or broken Mermaid syntax exists.
   - Commit and push to the configured GitHub Pages branch.
