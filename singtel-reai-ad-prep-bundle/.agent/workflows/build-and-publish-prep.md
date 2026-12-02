---
description: Generate all Singtel RE:AI AD interview prep modules from KB, build static site, verify, and push to GitHub Pages
---

# Workflow: Build & Publish AD Interview Prep

1. Read all files in `kb/` (`01` through `05`) and `.agent/skills/ad-interview-prep/SKILL.md`.
2. Audit the existing repository layout to determine where pages/assets live and how GitHub Pages is built/deployed.
3. Generate or update all 9 modules listed in `kb/04-topic-blueprint-and-gaps.md` using the strict format in `kb/05-answer-template-and-style.md`.
4. Ensure each module includes:
   - Executive summary table of key takeaways at the top
   - 8–12 high-probability AD-level Q&As
   - At least 1–2 Mermaid architecture/sequence diagrams per technical module
   - Explicit links back to Vinod's real proof points (Equinix Metal, MOH NAD, Juniper)
5. Build the site locally and verify HTML, links, navigation, and Mermaid blocks.
6. Provide a concise changelog of generated modules, then commit and push to GitHub Pages.
