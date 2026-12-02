(function () {
  const THEME_KEY = "reai_ad_prep_theme";
  const MASTERED_KEY = "reai_ad_prep_mastered";

  function getSavedTheme() {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === "dark" || saved === "light") return saved;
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
      if (el && el.tagName === "DETAILS") {
        el.open = true;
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

  document.addEventListener("DOMContentLoaded", function () {
    const theme = getSavedTheme();
    applyTheme(theme);

    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
      toggle.addEventListener("click", function () {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        localStorage.setItem(THEME_KEY, next);
        applyTheme(next);
      });
    }

    initMasterButtons();
    initExpandCollapse();
    initGlobalSearch();
    initHashOpen();
    initMobileMenu();
  });
})();
