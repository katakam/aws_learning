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

## Password Protection (AES-256-GCM for GitHub Pages)
Because GitHub Pages serves static files only and does not support server-side HTTP `401` Basic Auth, `scripts/build.py` encrypts every HTML page (`index.html`, `modules/*.html`) and `assets/search-index.js` at build time using **AES-256-GCM** + **PBKDF2-HMAC-SHA256** (210,000 iterations), unlocked in the browser via the standard Web Crypto API:
- **Configure password:** Stored locally in `.site-password` (gitignored) or passed via `SITE_PASSWORD='...' python3 scripts/build.py`.
- **Session behavior:** Entering the password once unlocks all modules and instant search for the browser session (`sessionStorage`), or across restarts if **"Remember on this browser"** is checked. Click **`🔒 Lock`** in the top bar anytime to clear the session.
- **Unencrypted local build (optional):** Run `python3 scripts/build.py --no-auth`.

## Local Preview & Rebuild
```bash
# Rebuild encrypted HTML + encrypted search index after editing content/*.md
python3 scripts/build.py

# Serve locally on http://localhost:8000 (Web Crypto requires https:// or http://localhost)
python3 -m http.server 8000
```

## Deploying to GitHub Pages
- **Important (Public Repo Security):** Only publish the **encrypted build artifacts** (`index.html`, `modules/`, `assets/`, `.nojekyll`) to a public GitHub Pages repository—do **not** copy `content/`, `kb/`, or `.site-password` into a public repo, otherwise raw Markdown sources would be readable in the repository tree.
- **As a subfolder inside `sap-c02`:**
  ```bash
  mkdir -p /path/to/sap-c02/singtel-reai-ad-prep
  cp -r index.html .nojekyll assets modules /path/to/sap-c02/singtel-reai-ad-prep/
  ```
- **As a standalone repository:** Push only the built static artifacts (`index.html`, `modules/`, `assets/`, `.nojekyll`) to your `gh-pages` branch (or use a **private** source repo if your GitHub plan supports Pages on private repos).
