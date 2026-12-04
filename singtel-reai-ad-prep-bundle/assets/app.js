(function () {
  const THEME_KEY = "reai_ad_prep_theme";
  const MASTERED_KEY = "reai_ad_prep_mastered";
  const AUTH_KEY = "reai_ad_prep_auth";

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) {
      bytes[i] = bin.charCodeAt(i);
    }
    return bytes;
  }

  function bytesToB64(bytes) {
    let bin = "";
    for (let i = 0; i < bytes.length; i++) {
      bin += String.fromCharCode(bytes[i]);
    }
    return btoa(bin);
  }

  function getSavedTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      if (saved === "dark" || saved === "light") return saved;
    } catch (_) {}
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = theme === "dark" ? "☀ Light" : "☾ Dark";
    renderMermaid(theme);
  }

  function renderMermaid(theme) {
    if (!window.mermaid) return;
    const nodes = document.querySelectorAll(".mermaid[data-src]");
    if (!nodes.length) return;
    window.mermaid.initialize({
      startOnLoad: false,
      theme: theme === "dark" ? "dark" : "default",
      securityLevel: "loose",
      flowchart: { useMaxWidth: true, htmlLabels: false },
      sequence: { useMaxWidth: true }
    });
    nodes.forEach(function (el) {
      el.removeAttribute("data-processed");
      el.textContent = el.getAttribute("data-src");
    });
    try {
      window.mermaid.run({ querySelector: ".mermaid[data-src]" });
    } catch (e) {
      console.error("Mermaid render error:", e);
    }
  }

  function getMastered() {
    try {
      return JSON.parse(localStorage.getItem(MASTERED_KEY) || "{}");
    } catch (_) {
      return {};
    }
  }

  function saveMastered(map) {
    try {
      localStorage.setItem(MASTERED_KEY, JSON.stringify(map));
    } catch (_) {}
  }

  function updateProgressUI() {
    const mastered = getMastered();
    const allItems = window.SEARCH_INDEX || [];
    const totalQA = allItems.filter(function (i) { return i.type === "qa" || i.type === "star"; }).length;
    const doneCount = Object.keys(mastered).filter(function (k) { return mastered[k]; }).length;
    const label = document.getElementById("progress-label");
    const fill = document.getElementById("progress-fill");
    if (label && totalQA > 0) {
      const pct = Math.min(100, Math.round((doneCount / totalQA) * 100));
      label.textContent = doneCount + " / " + totalQA + " mastered (" + pct + "%)";
      if (fill) fill.style.width = pct + "%";
    }
  }

  function initMasterButtons() {
    const mastered = getMastered();
    document.querySelectorAll("details.qa-card[data-qa-key]").forEach(function (card) {
      const key = card.getAttribute("data-qa-key");
      const btn = card.querySelector(".master-btn");
      const isDone = !!mastered[key];
      card.classList.toggle("mastered", isDone);
      if (btn) {
        btn.classList.toggle("active", isDone);
        btn.textContent = isDone ? "✓ Mastered" : "Mark done";
        btn.addEventListener("click", function (ev) {
          ev.preventDefault();
          ev.stopPropagation();
          const current = getMastered();
          const next = !current[key];
          if (next) current[key] = true;
          else delete current[key];
          saveMastered(current);
          card.classList.toggle("mastered", next);
          btn.classList.toggle("active", next);
          btn.textContent = next ? "✓ Mastered" : "Mark done";
          updateProgressUI();
        });
      }
    });
    updateProgressUI();
  }

  function initExpandCollapse() {
    const expandBtn = document.getElementById("expand-all");
    const collapseBtn = document.getElementById("collapse-all");
    const cards = function () { return document.querySelectorAll("details.qa-card"); };
    if (expandBtn) {
      expandBtn.addEventListener("click", function () {
        cards().forEach(function (c) { c.open = true; });
      });
    }
    if (collapseBtn) {
      collapseBtn.addEventListener("click", function () {
        cards().forEach(function (c) { c.open = false; });
      });
    }
    const filterInput = document.getElementById("page-filter");
    const filterCount = document.getElementById("filter-count");
    if (filterInput) {
      filterInput.addEventListener("input", function () {
        const q = filterInput.value.trim().toLowerCase();
        let shown = 0;
        const all = cards();
        all.forEach(function (c) {
          const text = c.textContent.toLowerCase();
          const match = !q || text.indexOf(q) !== -1;
          c.style.display = match ? "" : "none";
          if (match) shown++;
        });
        if (filterCount) {
          filterCount.textContent = q ? (shown + " of " + all.length + " matching") : (all.length + " items");
        }
      });
    }
  }

  function initGlobalSearch() {
    const input = document.getElementById("global-search");
    const panel = document.getElementById("search-results");
    if (!input || !panel) return;
    const basePrefix = document.body.getAttribute("data-root-prefix") || "";

    function escapeHtml(s) {
      return s.replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    }

    function runSearch() {
      const q = input.value.trim().toLowerCase();
      if (!q || q.length < 2) {
        panel.classList.remove("open");
        panel.innerHTML = "";
        return;
      }
      const index = window.SEARCH_INDEX || [];
      const terms = q.split(/\s+/).filter(Boolean);
      const matches = index.filter(function (item) {
        const hay = (item.title + " " + item.module + " " + item.text).toLowerCase();
        return terms.every(function (t) { return hay.indexOf(t) !== -1; });
      }).slice(0, 14);

      if (!matches.length) {
        panel.innerHTML = '<div style="padding:12px;color:var(--text-muted);font-size:13px;">No matching questions or topics for "' + escapeHtml(q) + '".</div>';
      } else {
        panel.innerHTML = matches.map(function (m) {
          return '<a class="search-item" href="' + basePrefix + m.url + '">' +
            '<div class="search-item-meta">' + escapeHtml(m.module) + '</div>' +
            '<div class="search-item-title">' + escapeHtml(m.title) + '</div>' +
            '<div class="search-item-snippet">' + escapeHtml(m.snippet) + '</div>' +
          '</a>';
        }).join("");
      }
      panel.classList.add("open");
    }

    input.addEventListener("input", runSearch);
    input.addEventListener("focus", runSearch);
    document.addEventListener("click", function (ev) {
      if (!panel.contains(ev.target) && ev.target !== input) {
        panel.classList.remove("open");
      }
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "/" && document.activeElement !== input && document.activeElement.tagName !== "INPUT") {
        ev.preventDefault();
        input.focus();
      } else if (ev.key === "Escape") {
        panel.classList.remove("open");
        input.blur();
      }
    });
  }

  function initHashOpen() {
    function openTarget() {
      if (!window.location.hash) return;
      const id = window.location.hash.slice(1);
      const el = document.getElementById(id);
      if (el) {
        if (el.tagName === "DETAILS") {
          el.open = true;
        }
        el.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
    openTarget();
    window.addEventListener("hashchange", openTarget);
  }

  function initMobileMenu() {
    const btn = document.getElementById("menu-toggle");
    const sidebar = document.getElementById("sidebar");
    if (!btn || !sidebar) return;
    btn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", function (ev) {
      if (window.innerWidth <= 860 && sidebar.classList.contains("open")) {
        if (!sidebar.contains(ev.target) && ev.target !== btn) {
          sidebar.classList.remove("open");
        }
      }
    });
  }

  function getSavedAuth() {
    try {
      const raw = sessionStorage.getItem(AUTH_KEY) || localStorage.getItem(AUTH_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  function saveAuth(salt, rawKeyBuf, remember) {
    const record = JSON.stringify({
      salt: salt,
      key: bytesToB64(new Uint8Array(rawKeyBuf))
    });
    try {
      sessionStorage.setItem(AUTH_KEY, record);
      if (remember) {
        localStorage.setItem(AUTH_KEY, record);
      } else {
        localStorage.removeItem(AUTH_KEY);
      }
    } catch (_) {}
  }

  function clearAuth() {
    try {
      sessionStorage.removeItem(AUTH_KEY);
      localStorage.removeItem(AUTH_KEY);
    } catch (_) {}
    window.SEARCH_INDEX = [];
  }

  async function deriveAesKey(password, saltB64, iterations) {
    const enc = new TextEncoder();
    const keyMaterial = await window.crypto.subtle.importKey(
      "raw",
      enc.encode(password),
      "PBKDF2",
      false,
      ["deriveKey"]
    );
    return window.crypto.subtle.deriveKey(
      {
        name: "PBKDF2",
        salt: b64ToBytes(saltB64),
        iterations: iterations || 210000,
        hash: "SHA-256"
      },
      keyMaterial,
      { name: "AES-GCM", length: 256 },
      true,
      ["decrypt"]
    );
  }

  async function importRawAesKey(keyB64) {
    return window.crypto.subtle.importKey(
      "raw",
      b64ToBytes(keyB64),
      { name: "AES-GCM", length: 256 },
      false,
      ["decrypt"]
    );
  }

  async function decryptEnvelope(aesKey, envelope) {
    const plainBuf = await window.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: b64ToBytes(envelope.iv) },
      aesKey,
      b64ToBytes(envelope.ct)
    );
    return new TextDecoder().decode(plainBuf);
  }

  function bootInteractiveUI() {
    const theme = getSavedTheme();
    applyTheme(theme);

    if (!window.mermaid) {
      const mScript = document.querySelector('script[src*="mermaid"]');
      if (mScript) {
        mScript.addEventListener("load", function () {
          renderMermaid(document.documentElement.getAttribute("data-theme") || "light");
        });
      }
    }

    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
      toggle.addEventListener("click", function () {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        try {
          localStorage.setItem(THEME_KEY, next);
        } catch (_) {}
        applyTheme(next);
      });
    }

    const lockBtn = document.getElementById("lock-btn");
    if (lockBtn) {
      lockBtn.addEventListener("click", function () {
        clearAuth();
        window.location.reload();
      });
    }

    initMasterButtons();
    initExpandCollapse();
    initGlobalSearch();
    initHashOpen();
    initMobileMenu();
  }

  async function mountDecryptedApp(aesKey, decryptedPageJson) {
    const pageData = JSON.parse(decryptedPageJson);
    if (window.ENCRYPTED_SEARCH_INDEX && !window.SEARCH_INDEX) {
      try {
        const searchJson = await decryptEnvelope(aesKey, window.ENCRYPTED_SEARCH_INDEX);
        window.SEARCH_INDEX = JSON.parse(searchJson);
      } catch (e) {
        console.error("Failed to decrypt search index:", e);
        window.SEARCH_INDEX = [];
      }
    }

    if (pageData.title) {
      document.title = pageData.title;
    }

    const appRoot = document.getElementById("app-root");
    const gate = document.getElementById("auth-gate");
    if (appRoot) {
      appRoot.innerHTML = pageData.body;
      appRoot.hidden = false;
    }
    if (gate) {
      gate.remove();
    }
    document.documentElement.removeAttribute("data-auth-pending");
    bootInteractiveUI();
  }

  async function initEncryptedPage(envelopeEl) {
    let envelope;
    try {
      envelope = JSON.parse(envelopeEl.textContent);
    } catch (e) {
      document.documentElement.removeAttribute("data-auth-pending");
      return;
    }

    const form = document.getElementById("auth-form");
    const pwInput = document.getElementById("auth-password");
    const togglePwBtn = document.getElementById("auth-toggle-pw");
    const rememberCheckbox = document.getElementById("auth-remember");
    const errorBox = document.getElementById("auth-error");
    const submitBtn = document.getElementById("auth-submit");

    function showError(msg) {
      if (!errorBox) return;
      errorBox.textContent = msg;
      errorBox.hidden = false;
    }

    if (!window.crypto || !window.crypto.subtle) {
      document.documentElement.removeAttribute("data-auth-pending");
      showError(
        "Web Crypto API requires HTTPS (GitHub Pages) or http://localhost. Run 'python3 -m http.server 8000' locally instead of file://."
      );
      if (submitBtn) submitBtn.disabled = true;
      return;
    }

    // Attempt silent unlock from sessionStorage / localStorage
    const saved = getSavedAuth();
    if (saved && saved.salt === envelope.salt && saved.key) {
      try {
        const cachedKey = await importRawAesKey(saved.key);
        const decryptedPageJson = await decryptEnvelope(cachedKey, envelope);
        await mountDecryptedApp(cachedKey, decryptedPageJson);
        return;
      } catch (_) {
        clearAuth();
      }
    }

    document.documentElement.removeAttribute("data-auth-pending");
    if (pwInput) pwInput.focus();

    if (togglePwBtn && pwInput) {
      togglePwBtn.addEventListener("click", function () {
        const show = pwInput.type === "password";
        pwInput.type = show ? "text" : "password";
        togglePwBtn.textContent = show ? "Hide" : "Show";
        togglePwBtn.setAttribute("aria-label", show ? "Hide password" : "Show password");
        pwInput.focus();
      });
    }

    if (form && pwInput) {
      form.addEventListener("submit", async function (ev) {
        ev.preventDefault();
        if (errorBox) errorBox.hidden = true;
        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.textContent = "Unlocking…";
        }
        try {
          const aesKey = await deriveAesKey(pwInput.value, envelope.salt, envelope.iter);
          const decryptedPageJson = await decryptEnvelope(aesKey, envelope);
          const rawKey = await window.crypto.subtle.exportKey("raw", aesKey);
          saveAuth(envelope.salt, rawKey, !!(rememberCheckbox && rememberCheckbox.checked));
          await mountDecryptedApp(aesKey, decryptedPageJson);
        } catch (_) {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = "Unlock";
          }
          showError("Incorrect password. Please try again.");
          pwInput.select();
        }
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const encryptedEl = document.getElementById("encrypted-page");
    if (encryptedEl) {
      initEncryptedPage(encryptedEl);
    } else {
      bootInteractiveUI();
    }
  });
})();
