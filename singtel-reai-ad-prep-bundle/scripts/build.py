#!/usr/bin/env python3
"""
Static site generator for the Singtel RE:AI Associate Director Interview Prep Book.
Zero external dependencies (Python 3 stdlib only).
Builds `index.html`, `modules/*.html`, and `assets/search-index.js` from `content/*.md`.
"""

import base64
import ctypes
import ctypes.util
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
MODULES_OUT_DIR = ROOT / "modules"
ASSETS_DIR = ROOT / "assets"
PASSWORD_FILE = ROOT / ".site-password"

MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
PBKDF2_ITERATIONS = 210000


def _load_libcrypto():
    lib_name = ctypes.util.find_library("crypto") or "libcrypto.so.3"
    lib = ctypes.CDLL(lib_name)
    lib.EVP_CIPHER_CTX_new.argtypes = []
    lib.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p
    lib.EVP_CIPHER_CTX_free.argtypes = [ctypes.c_void_p]
    lib.EVP_CIPHER_CTX_free.restype = None
    lib.EVP_aes_256_gcm.argtypes = []
    lib.EVP_aes_256_gcm.restype = ctypes.c_void_p
    lib.EVP_EncryptInit_ex.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.c_char_p,
    ]
    lib.EVP_EncryptInit_ex.restype = ctypes.c_int
    lib.EVP_CIPHER_CTX_ctrl.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_void_p,
    ]
    lib.EVP_CIPHER_CTX_ctrl.restype = ctypes.c_int
    lib.EVP_EncryptUpdate.argtypes = [
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_char_p,
        ctypes.c_int,
    ]
    lib.EVP_EncryptUpdate.restype = ctypes.c_int
    lib.EVP_EncryptFinal_ex.argtypes = [
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.EVP_EncryptFinal_ex.restype = ctypes.c_int
    return lib


_LIBCRYPTO = None


def aes_256_gcm_encrypt(key: bytes, plaintext: bytes) -> tuple[bytes, bytes]:
    """Encrypt plaintext with AES-256-GCM via OpenSSL libcrypto; returns (iv_12b, ciphertext_plus_16b_tag)."""
    global _LIBCRYPTO
    if _LIBCRYPTO is None:
        _LIBCRYPTO = _load_libcrypto()
    lib = _LIBCRYPTO
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")

    iv = os.urandom(12)
    ctx = lib.EVP_CIPHER_CTX_new()
    if not ctx:
        raise RuntimeError("EVP_CIPHER_CTX_new failed")
    try:
        if lib.EVP_EncryptInit_ex(ctx, lib.EVP_aes_256_gcm(), None, None, None) != 1:
            raise RuntimeError("EVP_EncryptInit_ex (cipher) failed")
        if lib.EVP_CIPHER_CTX_ctrl(ctx, 0x9, len(iv), None) != 1:  # EVP_CTRL_AEAD_SET_IVLEN
            raise RuntimeError("EVP_CTRL_AEAD_SET_IVLEN failed")
        if lib.EVP_EncryptInit_ex(ctx, None, None, key, iv) != 1:
            raise RuntimeError("EVP_EncryptInit_ex (key/iv) failed")

        out_buf = ctypes.create_string_buffer(len(plaintext) + 16)
        out_len = ctypes.c_int(0)
        if lib.EVP_EncryptUpdate(ctx, out_buf, ctypes.byref(out_len), plaintext, len(plaintext)) != 1:
            raise RuntimeError("EVP_EncryptUpdate failed")
        total_len = out_len.value

        final_buf = ctypes.create_string_buffer(16)
        final_len = ctypes.c_int(0)
        if lib.EVP_EncryptFinal_ex(ctx, final_buf, ctypes.byref(final_len)) != 1:
            raise RuntimeError("EVP_EncryptFinal_ex failed")

        ct = out_buf.raw[:total_len] + final_buf.raw[: final_len.value]
        tag_buf = ctypes.create_string_buffer(16)
        if lib.EVP_CIPHER_CTX_ctrl(ctx, 0x10, 16, tag_buf) != 1:  # EVP_CTRL_AEAD_GET_TAG
            raise RuntimeError("EVP_CTRL_AEAD_GET_TAG failed")
        return iv, ct + tag_buf.raw
    finally:
        lib.EVP_CIPHER_CTX_free(ctx)


def make_encrypted_envelope(aes_key: bytes, salt: bytes, plaintext_str: str) -> dict:
    iv, ct_and_tag = aes_256_gcm_encrypt(aes_key, plaintext_str.encode("utf-8"))
    return {
        "v": 1,
        "iter": PBKDF2_ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "ct": base64.b64encode(ct_and_tag).decode("ascii"),
    }


def load_site_password() -> str | None:
    if "--no-auth" in sys.argv:
        return None
    env_pw = os.environ.get("SITE_PASSWORD")
    if env_pw:
        return env_pw
    if PASSWORD_FILE.exists():
        pw = PASSWORD_FILE.read_text(encoding="utf-8").rstrip("\r\n")
        if pw:
            return pw
    return None


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    return re.sub(r"[\s-]+", "-", s)[:64] or "section"


def parse_frontmatter(raw: str):
    if not raw.startswith("---\n"):
        return {}, raw
    end = raw.find("\n---\n", 4)
    if end == -1:
        return {}, raw
    fm_block = raw[4:end]
    body = raw[end + 5:]
    meta = {}
    for line in fm_block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, body


def render_inline(text: str) -> str:
    # Protect inline code first
    code_spans = []

    def repl_code(m):
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    t = re.sub(r"`([^`]+)`", repl_code, text)
    t = html.escape(t)
    # Links [label](url)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    # Bold + Italic
    t = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", t)
    # Bold
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    # Italic
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    # Restore code spans
    for i, c in enumerate(code_spans):
        t = t.replace(f"\x00CODE{i}\x00", c)
    return t


def classify_qa_li(raw_line: str) -> str:
    s = raw_line.lower()
    if "executive answer" in s or "scenario / prompt" in s or "target persona" in s:
        return "sec-exec"
    if "associate director lens" in s or "why this signals ad seniority" in s:
        return "sec-ad"
    if "vinod's proof point" in s or "vinod’s proof point" in s or "measurable result" in s:
        return "sec-proof"
    if "java 5 / classic bridge" in s or "singtel re:ai transferability" in s:
        return "sec-bridge"
    if "follow-up trap" in s or "what to listen for" in s:
        return "sec-trap"
    return ""


def render_markdown_blocks(md_text: str, is_qa_body: bool = False):
    """Render Markdown to HTML supporting headings, tables, nested lists, code, mermaid, callouts."""
    lines = md_text.splitlines()
    out = []
    toc = []
    mermaid_count = 0
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code or Mermaid
        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            code_str = "\n".join(code_lines)
            if lang == "mermaid":
                mermaid_count += 1
                # Look ahead for optional caption starting with *...* (skipping optional blank line)
                caption = ""
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and re.match(r"^\*[^*].*\*\s*$", lines[j].strip()):
                    caption = lines[j].strip().strip("*")
                    i = j + 1
                escaped_src = html.escape(code_str, quote=True)
                out.append(
                    f'<div class="diagram-card">'
                    f'<div class="mermaid" data-src="{escaped_src}">{html.escape(code_str)}</div>'
                    + (f'<div class="diagram-caption">{render_inline(caption)}</div>' if caption else "")
                    + "</div>"
                )
            else:
                out.append(f'<pre><code class="lang-{html.escape(lang)}">{html.escape(code_str)}</code></pre>')
            continue

        # Headings
        hm = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            title = hm.group(2).strip()
            sid = slugify(title)
            if lvl in (2, 3):
                toc.append((lvl, title, sid))
            out.append(f'<h{lvl} id="{sid}">{render_inline(title)}</h{lvl}>')
            i += 1
            continue

        # Blockquote / Callout
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f'<div class="callout">{render_inline(" ".join(bq_lines))}</div>')
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < n and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # skip header and separator
            rows = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row_cells)
                i += 1
            th_html = "".join(f"<th>{render_inline(c)}</th>" for c in header_cells)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>')
            continue

        # Unordered list (supports 1 level of nested sub-bullets)
        if re.match(r"^[-*]\s+", stripped):
            items_html = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                cur = lines[i]
                indent = len(cur) - len(cur.lstrip(" "))
                text = re.sub(r"^\s*[-*]\s+", "", cur)
                if indent == 0:
                    cls = classify_qa_li(text) if is_qa_body else ""
                    sub_items = []
                    i += 1
                    while i < n:
                        nxt = lines[i]
                        if not nxt.strip():
                            i += 1
                            continue
                        nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                        if nxt_indent >= 2 and re.match(r"^\s*[-*]\s+", nxt):
                            sub_items.append(re.sub(r"^\s*[-*]\s+", "", nxt))
                            i += 1
                        else:
                            break
                    sub_html = ""
                    if sub_items:
                        sub_html = "<ul>" + "".join(f"<li>{render_inline(s)}</li>" for s in sub_items) + "</ul>"
                    cls_attr = f' class="{cls}"' if cls else ""
                    items_html.append(f"<li{cls_attr}>{render_inline(text)}{sub_html}</li>")
                else:
                    items_html.append(f"<li>{render_inline(text)}</li>")
                    i += 1
            out.append("<ul>" + "".join(items_html) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            ol_items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                ol_items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join(f"<li>{render_inline(x)}</li>" for x in ol_items) + "</ol>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith(">")
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or ("|" in nxt and i + 1 < n and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()))
            ):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f"<p>{render_inline(' '.join(p_lines))}</p>")

    return "\n".join(out), toc, mermaid_count


def render_module_body(body_md: str, module_meta: dict, page_href: str):
    """Split module body into regular sections + collapsible Q&A / STAR cards."""
    # Split on `### Q...:` or `### STAR ...:` blocks
    lines = body_md.splitlines()
    segments = []
    buf = []
    cur_card = None

    card_re = re.compile(r"^###\s+((?:Q\d+\.\d+)|(?:STAR\s+\d+))\s*:\s*(.+)$")

    for line in lines:
        m = card_re.match(line.strip())
        if m:
            if cur_card:
                segments.append(("card", cur_card[0], cur_card[1], "\n".join(buf)))
            elif buf:
                segments.append(("prose", "\n".join(buf)))
            buf = []
            cur_card = (m.group(1).strip(), m.group(2).strip())
        elif line.strip().startswith("## ") and cur_card:
            segments.append(("card", cur_card[0], cur_card[1], "\n".join(buf)))
            cur_card = None
            buf = [line]
        else:
            buf.append(line)

    if cur_card:
        segments.append(("card", cur_card[0], cur_card[1], "\n".join(buf)))
    elif buf:
        segments.append(("prose", "\n".join(buf)))

    html_parts = []
    toc = []
    search_items = []
    qa_count = 0
    mermaid_total = 0
    toolbar_inserted = False

    for seg in segments:
        if seg[0] == "prose":
            h, t, mc = render_markdown_blocks(seg[1], is_qa_body=False)
            html_parts.append(h)
            toc.extend(t)
            mermaid_total += mc
        else:
            _, code_id, q_title, q_body_md = seg
            if not toolbar_inserted:
                toolbar_inserted = True
                html_parts.append(
                    '<div class="toolbar">'
                    '<div class="toolbar-left">'
                    '<input id="page-filter" class="filter-input" type="search" placeholder="Filter questions on this page..." />'
                    '<span id="filter-count" style="font-size:12.5px;color:var(--text-light);"></span>'
                    '</div>'
                    '<div class="toolbar-left">'
                    '<button id="expand-all" class="btn-sm" type="button">Expand All</button>'
                    '<button id="collapse-all" class="btn-sm" type="button">Collapse All</button>'
                    '</div>'
                    '</div>'
                )
            qa_count += 1
            sid = slugify(f"{code_id}-{q_title}")
            is_star = code_id.upper().startswith("STAR")
            card_cls = "qa-card star-card" if is_star else "qa-card"
            q_html, _, mc = render_markdown_blocks(q_body_md, is_qa_body=True)
            mermaid_total += mc
            qa_key = f"{module_meta['id']}::{code_id}"
            toc.append((3, f"{code_id}: {q_title[:42]}" + ("…" if len(q_title) > 42 else ""), sid))
            html_parts.append(
                f'<details class="{card_cls}" id="{sid}" data-qa-key="{html.escape(qa_key)}">'
                f'<summary>'
                f'<span class="qa-summary-left">'
                f'<span class="qa-id">{html.escape(code_id)}</span>'
                f'<span>{render_inline(q_title)}</span>'
                f'</span>'
                f'<span class="qa-summary-right">'
                f'<button type="button" class="master-btn">Mark done</button>'
                f'<span class="qa-chevron">▶</span>'
                f'</span>'
                f'</summary>'
                f'<div class="qa-body">{q_html}</div>'
                f'</details>'
            )
            plain_text = re.sub(r"[*_`#>-]", " ", q_body_md)
            plain_text = re.sub(r"\s+", " ", plain_text).strip()
            search_items.append({
                "type": "star" if is_star else "qa",
                "module": f"Module {module_meta['number']}: {module_meta['short_title']}",
                "title": f"{code_id}: {q_title}",
                "snippet": plain_text[:200],
                "text": plain_text[:900],
                "url": f"{page_href}#{sid}",
            })

    return "\n".join(html_parts), toc, search_items, qa_count, mermaid_total


def badge_class(badge: str) -> str:
    b = badge.lower()
    if "bridge" in b:
        return "badge badge-bridge"
    if "superpower" in b:
        return "badge badge-superpower"
    if "exec" in b or "10-min" in b:
        return "badge badge-exec"
    return "badge badge-core"


def build_shell(
    title: str,
    active_id: str,
    root_prefix: str,
    modules: list,
    hero_html: str,
    body_html: str,
    toc: list,
    pager_html: str,
    encryption_ctx: tuple[bytes, bytes] | None = None,
) -> str:
    nav_links = [
        f'<a class="nav-link{" active" if active_id == "home" else ""}" href="{root_prefix}index.html">'
        f'<span class="nav-num">00</span><span>10-Min Cheat Sheet</span></a>'
    ]
    for m in modules:
        act = " active" if active_id == m["id"] else ""
        nav_links.append(
            f'<a class="nav-link{act}" href="{root_prefix}modules/{m["slug"]}.html">'
            f'<span class="nav-num">{html.escape(m["number"])}</span>'
            f'<span>{html.escape(m["short_title"])}</span></a>'
        )

    toc_html = ""
    if toc:
        toc_items = []
        for lvl, label, sid in toc:
            cls = ' class="toc-h3"' if lvl == 3 else ""
            toc_items.append(f'<li{cls}><a href="#{sid}">{html.escape(label)}</a></li>')
        toc_html = f'<aside class="toc"><div class="toc-title">On This Page</div><ul>{"".join(toc_items)}</ul></aside>'

    lock_btn_html = (
        '\n      <button id="lock-btn" class="icon-btn" type="button" title="Lock session">🔒 Lock</button>'
        if encryption_ctx is not None
        else ""
    )

    app_markup = f"""  <header class="topbar">
    <div class="topbar-left">
      <button id="menu-toggle" class="menu-btn" type="button" aria-label="Toggle menu">☰</button>
      <a class="brand" href="{root_prefix}index.html">
        <span class="brand-mark">RE</span>
        <span>Singtel RE:AI — AD Prep</span>
        <span class="brand-sub">| Vinod Katakam</span>
      </a>
    </div>
    <div class="topbar-right">
      <div class="search-box">
        <input id="global-search" class="search-input" type="search" placeholder="Search all modules..." autocomplete="off" />
        <span class="search-kbd">/</span>
      </div>
      <button id="theme-toggle" class="icon-btn" type="button">☾ Dark</button>{lock_btn_html}
    </div>
  </header>
  <div id="search-results" class="search-results" role="listbox"></div>

  <div class="layout">
    <nav id="sidebar" class="sidebar" aria-label="Modules">
      <div class="sidebar-section">Quick Start</div>
      {nav_links[0]}
      <div class="sidebar-section">9 Study Modules</div>
      {"".join(nav_links[1:])}
      <div class="sidebar-progress">
        <div style="font-weight:600;color:var(--text);">Revision Progress</div>
        <div id="progress-label">0 mastered</div>
        <div class="progress-bar-track"><div id="progress-fill" class="progress-bar-fill"></div></div>
      </div>
    </nav>

    <div class="main-wrap">
      <main class="main-content">
        {hero_html}
        {body_html}
        {pager_html}
      </main>
    </div>

    {toc_html}
  </div>"""

    full_title = f"{title} — Singtel RE:AI AD Prep"

    if encryption_ctx is None:
        return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(full_title)}</title>
  <link rel="stylesheet" href="{root_prefix}assets/style.css" />
  <script src="{MERMAID_CDN}" defer></script>
  <script src="{root_prefix}assets/search-index.js" defer></script>
  <script src="{root_prefix}assets/app.js" defer></script>
</head>
<body data-root-prefix="{root_prefix}">
{app_markup}
</body>
</html>
"""

    aes_key, site_salt = encryption_ctx
    payload_json = json.dumps({"title": full_title, "body": app_markup}, ensure_ascii=False)
    envelope = make_encrypted_envelope(aes_key, site_salt, payload_json)
    envelope_str = json.dumps(envelope, separators=(",", ":"))

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="robots" content="noindex, nofollow" />
  <title>Authentication Required</title>
  <script>
    (function () {{
      try {{
        var t = localStorage.getItem("reai_ad_prep_theme");
        if (t === "dark" || t === "light") document.documentElement.setAttribute("data-theme", t);
        else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) document.documentElement.setAttribute("data-theme", "dark");
        if (sessionStorage.getItem("reai_ad_prep_auth") || localStorage.getItem("reai_ad_prep_auth")) {{
          document.documentElement.setAttribute("data-auth-pending", "1");
        }}
      }} catch (_) {{}}
    }})();
  </script>
  <link rel="stylesheet" href="{root_prefix}assets/style.css" />
  <script src="{MERMAID_CDN}" defer></script>
  <script src="{root_prefix}assets/search-index.js" defer></script>
  <script src="{root_prefix}assets/app.js" defer></script>
</head>
<body data-root-prefix="{root_prefix}">
  <div id="auth-gate" class="auth-gate">
    <div class="auth-card" role="dialog" aria-labelledby="auth-title" aria-modal="true">
      <div class="auth-icon" aria-hidden="true">🔒</div>
      <h1 id="auth-title" class="auth-title">Authentication Required</h1>
      <p class="auth-subtitle">Enter password to unlock protected GitHub Pages content.</p>
      <form id="auth-form" class="auth-form">
        <input type="text" name="username" autocomplete="username" value="admin" tabindex="-1" aria-hidden="true" style="display:none" />
        <label class="auth-label" for="auth-password">Password</label>
        <div class="auth-input-wrap">
          <input id="auth-password" class="auth-input" type="password" name="password" placeholder="Enter password" autocomplete="current-password" required autofocus />
          <button id="auth-toggle-pw" class="auth-pw-toggle" type="button" aria-label="Show password">Show</button>
        </div>
        <label class="auth-remember">
          <input id="auth-remember" type="checkbox" />
          <span>Remember on this browser</span>
        </label>
        <div id="auth-error" class="auth-error" role="alert" hidden></div>
        <button id="auth-submit" class="auth-submit" type="submit">Unlock</button>
      </form>
    </div>
  </div>
  <script id="encrypted-page" type="application/json">{envelope_str}</script>
  <div id="app-root" hidden></div>
</body>
</html>
"""


def build_home_html(modules: list, encryption_ctx: tuple[bytes, bytes] | None = None) -> str:
    home_md_path = CONTENT_DIR / "00-home-cheatsheet.md"
    home_body_html = ""
    home_toc = []
    if home_md_path.exists():
        _, body = parse_frontmatter(home_md_path.read_text(encoding="utf-8"))
        home_body_html, home_toc, _ = render_markdown_blocks(body)

    cards = []
    for m in modules:
        cards.append(
            f'<a class="module-card" href="modules/{m["slug"]}.html">'
            f'<div class="module-card-top">'
            f'<span class="nav-num">Module {html.escape(m["number"])}</span>'
            f'<span class="{badge_class(m["badge"])}">{html.escape(m["badge"])}</span>'
            f'</div>'
            f'<h3>{html.escape(m["title"])}</h3>'
            f'<p>{html.escape(m["description"])}</p>'
            f'<div class="module-card-foot">'
            f'<span>{m["qa_count"]} interactive cards</span>'
            f'<span>{html.escape(m["read_time"])}</span>'
            f'</div>'
            f'</a>'
        )

    hero = (
        '<section class="hero">'
        '<div class="hero-meta">'
        '<span class="badge badge-core">Singtel RE:AI · Digital InfraCo</span>'
        '<span class="badge badge-exec">Associate Director, Product Engineering</span>'
        '<span class="badge badge-superpower">10-Minute Pre-Interview Command Center</span>'
        '</div>'
        '<h1>Singtel RE:AI — Associate Director Interview Prep Book</h1>'
        '<p>Tailored to <strong>Vinod Katakam</strong> (18 yrs distributed systems, Equinix Metal bare-metal/K8s/Kafka, MOH NAD zero-trust GCC CStack/Backstage/MLOps, Juniper). '
        'Every question is calibrated for AD-level trade-offs, multi-team governance, Java 5 → 21+ bridging, and GPU/AI private cloud economics.</p>'
        '</section>'
    )

    grid_section = (
        '<h2 id="module-directory">9-Module Study Roadmap</h2>'
        f'<div class="module-grid">{"".join(cards)}</div>'
    )
    toc = [(2, "9-Module Study Roadmap", "module-directory")] + home_toc

    pager = (
        '<div class="pager"><span></span>'
        f'<a class="pager-link" href="modules/{modules[0]["slug"]}.html">'
        '<span class="pager-dir">Start Studying →</span>'
        f'<span class="pager-title">Module 01: {html.escape(modules[0]["short_title"])}</span>'
        '</a></div>'
    )

    return build_shell(
        title="10-Min Pre-Interview Cheat Sheet",
        active_id="home",
        root_prefix="",
        modules=modules,
        hero_html=hero,
        body_html=grid_section + home_body_html,
        toc=toc,
        pager_html=pager,
        encryption_ctx=encryption_ctx,
    )


def main():
    MODULES_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    password = load_site_password()
    encryption_ctx = None
    if password:
        site_salt = os.urandom(16)
        aes_key = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            site_salt,
            PBKDF2_ITERATIONS,
            dklen=32,
        )
        encryption_ctx = (aes_key, site_salt)

    md_files = sorted(
        p for p in CONTENT_DIR.glob("*.md")
        if not p.name.startswith("00-")
    )
    if not md_files:
        raise SystemExit("No module markdown files found in content/")

    parsed_modules = []
    all_search_items = []

    for p in md_files:
        raw = p.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        slug = p.stem
        meta.setdefault("id", slug)
        meta.setdefault("number", slug[:2])
        meta.setdefault("title", slug)
        meta.setdefault("short_title", meta["title"])
        meta.setdefault("badge", "Core")
        meta.setdefault("read_time", "15 min")
        meta.setdefault("description", "")
        meta["slug"] = slug
        meta["body"] = body
        parsed_modules.append(meta)

    # First render each module to compute qa counts & search index
    rendered_pages = []
    for m in parsed_modules:
        page_href = f"modules/{m['slug']}.html"
        body_html, toc, search_items, qa_count, mermaid_count = render_module_body(m["body"], m, page_href)
        m["qa_count"] = qa_count
        m["mermaid_count"] = mermaid_count
        all_search_items.extend(search_items)
        all_search_items.append({
            "type": "module",
            "module": f"Module {m['number']}",
            "title": m["title"],
            "snippet": m["description"],
            "text": m["description"],
            "url": page_href,
        })
        rendered_pages.append((m, body_html, toc))

    # Write module HTML files
    for idx, (m, body_html, toc) in enumerate(rendered_pages):
        hero = (
            '<section class="hero">'
            '<div class="hero-meta">'
            f'<span class="badge">Module {html.escape(m["number"])}</span>'
            f'<span class="{badge_class(m["badge"])}">{html.escape(m["badge"])}</span>'
            f'<span class="badge">{m["qa_count"]} interactive cards</span>'
            f'<span class="badge">{m["mermaid_count"]} diagrams</span>'
            f'<span class="badge">{html.escape(m["read_time"])}</span>'
            '</div>'
            f'<h1>{html.escape(m["title"])}</h1>'
            f'<p>{html.escape(m["description"])}</p>'
            '</section>'
        )
        prev_link = (
            '<a class="pager-link" href="../index.html"><span class="pager-dir">← Previous</span><span class="pager-title">10-Min Cheat Sheet</span></a>'
            if idx == 0
            else f'<a class="pager-link" href="{parsed_modules[idx - 1]["slug"]}.html"><span class="pager-dir">← Previous</span><span class="pager-title">Module {parsed_modules[idx - 1]["number"]}: {html.escape(parsed_modules[idx - 1]["short_title"])}</span></a>'
        )
        next_link = (
            '<span></span>'
            if idx == len(parsed_modules) - 1
            else f'<a class="pager-link" href="{parsed_modules[idx + 1]["slug"]}.html"><span class="pager-dir">Next →</span><span class="pager-title">Module {parsed_modules[idx + 1]["number"]}: {html.escape(parsed_modules[idx + 1]["short_title"])}</span></a>'
        )
        pager = f'<div class="pager">{prev_link}{next_link}</div>'
        page_html = build_shell(
            title=f"Module {m['number']}: {m['short_title']}",
            active_id=m["id"],
            root_prefix="../",
            modules=parsed_modules,
            hero_html=hero,
            body_html=body_html,
            toc=toc,
            pager_html=pager,
            encryption_ctx=encryption_ctx,
        )
        (MODULES_OUT_DIR / f"{m['slug']}.html").write_text(page_html, encoding="utf-8")

    # Write home page
    (ROOT / "index.html").write_text(
        build_home_html(parsed_modules, encryption_ctx=encryption_ctx),
        encoding="utf-8",
    )

    # Write search index JS (encrypted when password protection is active)
    search_json = json.dumps(all_search_items, ensure_ascii=False)
    if encryption_ctx is not None:
        aes_key, site_salt = encryption_ctx
        idx_env = make_encrypted_envelope(aes_key, site_salt, search_json)
        (ASSETS_DIR / "search-index.js").write_text(
            "window.ENCRYPTED_SEARCH_INDEX = " + json.dumps(idx_env, separators=(",", ":")) + ";\n",
            encoding="utf-8",
        )
    else:
        (ASSETS_DIR / "search-index.js").write_text(
            "window.SEARCH_INDEX = " + search_json + ";\n",
            encoding="utf-8",
        )

    total_qas = sum(m["qa_count"] for m in parsed_modules)
    total_diagrams = sum(m["mermaid_count"] for m in parsed_modules)
    auth_mode = f"AES-256-GCM encrypted (PBKDF2 {PBKDF2_ITERATIONS} iter)" if encryption_ctx else "unencrypted"
    print(f"Built {len(parsed_modules)} modules + index.html [{auth_mode}] | {total_qas} Q&A/STAR cards | {total_diagrams} Mermaid diagrams | {len(all_search_items)} search entries")
    for m in parsed_modules:
        print(f"  - Module {m['number']} ({m['slug']}.html): {m['qa_count']} cards, {m['mermaid_count']} diagrams")


if __name__ == "__main__":
    main()
