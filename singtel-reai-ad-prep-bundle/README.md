# Singtel RE:AI — Associate Director, Product Engineering Interview Prep Book

Fast-scanning, static GitHub Pages study book tailored to **Vinod Katakam** for the **Associate Director, Product Engineering** interview at **Singtel RE:AI (Digital InfraCo)**.

## What's Inside
- **Landing Page (`index.html`):** 10-Minute Pre-Interview Cheat Sheet, positioning pitch, architecture overview diagram, global instant search (`/`), and 9-module directory.
- **9 Study Modules (`modules/*.html`, authored in `content/*.md`):**
  1. **Module 01:** Singtel RE:AI Platform & GPU/AI Private Cloud Architecture (10 Q&As, 2 diagrams)
  2. **Module 02:** Modern Java — Java 5 → Java 21+ Architectural Bridge (11 Q&As with Java 5 Bridges, 2 diagrams)
  3. **Module 03:** Spring Boot 3.x in Production & Microservices (11 Q&As with Classic Bridges, 2 diagrams)
  4. **Module 04:** Event-Driven Architecture & Kafka at Scale (10 Q&As, 2 diagrams)
  5. **Module 05:** Kubernetes, Private Cloud & GPU Scheduling (10 Q&As, 2 diagrams)
  6. **Module 06:** Modern SPA Frontend Architecture & API Contracts (9 Q&As, 2 diagrams)
  7. **Module 07:** CI/CD, Observability, Security, Compliance & SRE (10 Q&As, 2 diagrams)
  8. **Module 08:** Associate Director Leadership, Multi-Team Delivery & 8 Ready-to-Use STAR Stories (16 cards, 1 diagram)
  9. **Module 09:** Rapid-Fire Cheat Sheet & Strategic Questions to Ask the Singtel RE:AI Panel (cheat tables + 9 persona cards)

## Local Preview & Rebuild
```bash
# Rebuild HTML + search index after editing content/*.md
python3 scripts/build.py

# Serve locally on http://localhost:8000
python3 -m http.server 8000
```
*(Relative asset paths and an embedded JS search index mean `index.html` also works directly via `file://` or inside any GitHub Pages subdirectory.)*

## Deploying to GitHub Pages
- **As a subfolder inside `sap-c02`:** Copy this directory (or `index.html`, `modules/`, `assets/`, `.nojekyll`) into your `sap-c02` repository (e.g., `sap-c02/singtel-reai-ad-prep/`), commit, and push.
- **As a standalone repository:** Initialize git (`git init`), add your GitHub remote, push `main`, and enable GitHub Pages from `main / (root)`.
