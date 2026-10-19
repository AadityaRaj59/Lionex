#!/usr/bin/env python3
"""Final UI follow-up for Lionex: mobile breakpoints, post icons, and bottom nav.
Run from the Lionex repository root. Creates a rollback copy outside the repo.
"""
from __future__ import annotations

import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd().resolve()
if not (ROOT / "run.py").is_file() or not (ROOT / "templates").is_dir():
    sys.exit("ERROR: Run this from the Lionex project root (the directory containing run.py and templates/).")

CHANGES: dict[str, str] = {}
ORIGINALS: dict[str, str | None] = {}


def load(rel: str) -> str:
    if rel not in CHANGES:
        path = ROOT / rel
        if not path.is_file():
            raise RuntimeError(f"Required file not found: {rel}")
        ORIGINALS[rel] = path.read_text(encoding="utf-8")
        CHANGES[rel] = ORIGINALS[rel] or ""
    return CHANGES[rel]


def stage(rel: str, content: str) -> None:
    if rel not in ORIGINALS:
        path = ROOT / rel
        ORIGINALS[rel] = path.read_text(encoding="utf-8") if path.is_file() else None
    CHANGES[rel] = content


CSS = r'''/* Lionex final mobile UI correction — added as a separate last-loaded stylesheet. */
@media (max-width: 1024px) {
  /* Shared five-item bottom navigation; keep it above mobile browser safe areas. */
  .mobile-nav {
    display: flex !important;
    position: fixed !important;
    left: 12px !important;
    right: 12px !important;
    bottom: max(10px, env(safe-area-inset-bottom)) !important;
    z-index: 99990 !important;
    height: 72px !important;
    padding: 7px 6px !important;
    box-sizing: border-box !important;
    align-items: center !important;
    justify-content: space-around !important;
    gap: 2px !important;
    border: 1px solid #292929 !important;
    border-radius: 25px !important;
    background: rgba(12, 12, 12, .97) !important;
    box-shadow: 0 10px 32px rgba(0, 0, 0, .42) !important;
    -webkit-backdrop-filter: blur(22px) !important;
    backdrop-filter: blur(22px) !important;
    visibility: visible !important;
    opacity: 1 !important;
  }
  .mobile-nav a,
  .mobile-nav .mobile-nav-item {
    display: flex !important;
    flex: 1 1 0 !important;
    min-width: 0 !important;
    height: 100% !important;
    padding: 5px 2px !important;
    box-sizing: border-box !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 5px !important;
    border-radius: 16px !important;
    color: #929292 !important;
    text-decoration: none !important;
    background: transparent !important;
    visibility: visible !important;
  }
  .mobile-nav a.active,
  .mobile-nav .mobile-nav-item.active {
    color: #fff !important;
    background: #191919 !important;
  }
  .mobile-nav svg {
    display: block !important;
    width: 21px !important;
    height: 21px !important;
    min-width: 21px !important;
    stroke: currentColor !important;
    color: currentColor !important;
    opacity: 1 !important;
    visibility: visible !important;
  }
  .mobile-nav span {
    display: block !important;
    color: currentColor !important;
    font-size: 10px !important;
    font-weight: 550 !important;
    line-height: 1 !important;
    white-space: nowrap !important;
  }
  body { padding-bottom: 96px !important; }

  /* Real dashboard classes are .tab-btn, not .feed-tab. */
  .dashboard-feed-tabs,
  .dashboard-feed-tabs > *,
  .dashboard-feed-tabs .feed-tabs {
    background: #050505 !important;
    border-color: #222 !important;
    color: #f4f4f5 !important;
  }
  .dashboard-feed-tabs .tab-btn,
  .dashboard-feed-tabs .feed-tabs .tab-btn {
    flex: 1 0 auto !important;
    min-height: 48px !important;
    color: #a8a8a8 !important;
    background: transparent !important;
    border-color: transparent !important;
    box-shadow: none !important;
  }
  .dashboard-feed-tabs .tab-btn svg,
  .dashboard-feed-tabs .tab-btn i,
  .dashboard-feed-tabs .tab-btn span {
    color: currentColor !important;
    stroke: currentColor !important;
  }
  .dashboard-feed-tabs .tab-btn.active {
    color: #fff !important;
    background: #151515 !important;
    border-color: #292929 !important;
    box-shadow: inset 0 -2px 0 #3b82f6 !important;
  }
  .dashboard-feed-tabs .tab-btn:hover { background: #111 !important; color: #fff !important; }

  /* Keep dashboard content clear of the floating nav. */
  .center-column, .dashboard-main, .dashboard-content { padding-bottom: 92px !important; }

  /* Post detail page was inheriting light-theme heading/action styles. */
  body.post-detail-page {
    min-height: 100vh !important;
    box-sizing: border-box !important;
    margin: 0 !important;
    color: #f5f5f5 !important;
    background: #000 !important;
    padding-bottom: 110px !important;
  }
  .post-detail-page .main {
    display: block !important;
    width: 100% !important;
    min-height: 100vh !important;
    margin: 0 !important;
    padding: 0 0 100px !important;
    box-sizing: border-box !important;
    background: #000 !important;
  }
  .post-detail-page .sidebar,
  .post-detail-page .side-panel { display: none !important; }
  .post-detail-page .center-column {
    display: block !important;
    width: 100% !important;
    max-width: 820px !important;
    margin: 0 auto !important;
    padding: 12px 14px 24px !important;
    box-sizing: border-box !important;
    color: #f5f5f5 !important;
    background: #000 !important;
  }
  .post-detail-page .topbar {
    margin: 0 0 16px !important;
    padding: 4px 0 12px !important;
    border-color: #242424 !important;
    background: #000 !important;
  }
  .post-detail-page .topbar h1,
  .post-detail-page .topbar h2,
  .post-detail-page .topbar p,
  .post-detail-page .card-header,
  .post-detail-page .card-header h3,
  .post-detail-page .post-name,
  .post-detail-page .post-header,
  .post-detail-page .post-meta,
  .post-detail-page .comment-body,
  .post-detail-page .comment-body strong,
  .post-detail-page .post-card > p,
  .post-detail-page .post-card .news-link {
    color: #f4f4f5 !important;
  }
  .post-detail-page .topbar h1 { margin: 0 0 5px !important; font-size: 25px !important; font-weight: 750 !important; }
  .post-detail-page .topbar p,
  .post-detail-page .post-handle,
  .post-detail-page .post-time,
  .post-detail-page .comment-body p { color: #a3a3a3 !important; }
  .post-detail-page .post-card {
    position: relative !important;
    margin: 0 0 14px !important;
    padding: 14px !important;
    color: #f5f5f5 !important;
    background: #050505 !important;
    border: 1px solid #222 !important;
    border-radius: 16px !important;
    box-shadow: none !important;
  }
  .post-detail-page .post-actions {
    display: flex !important;
    width: 100% !important;
    margin-top: 16px !important;
    padding-top: 10px !important;
    align-items: center !important;
    justify-content: space-around !important;
    gap: 4px !important;
    border-top: 1px solid #242424 !important;
  }
  .post-detail-page .post-actions .action-btn {
    display: inline-flex !important;
    flex: 1 1 0 !important;
    min-width: 0 !important;
    min-height: 42px !important;
    height: auto !important;
    padding: 8px 4px !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 6px !important;
    color: #d4d4d8 !important;
    background: transparent !important;
    border: 0 !important;
    border-radius: 10px !important;
    text-decoration: none !important;
    font-size: 12px !important;
    font-weight: 650 !important;
    opacity: 1 !important;
    visibility: visible !important;
  }
  .post-detail-page .post-actions .action-btn svg {
    display: block !important;
    flex: 0 0 20px !important;
    width: 20px !important;
    height: 20px !important;
    stroke: currentColor !important;
    color: currentColor !important;
    fill: none !important;
    opacity: 1 !important;
    visibility: visible !important;
  }
  .post-detail-page .post-actions .action-btn span { color: currentColor !important; }
  .post-detail-page .post-actions .action-btn.active,
  .post-detail-page .post-actions .action-btn.liked { color: #60a5fa !important; }
  .post-detail-page .comment-form { display:flex !important; gap:8px !important; }
  .post-detail-page .comment-input {
    min-width: 0 !important; flex: 1 1 auto !important;
    color: #f5f5f5 !important; background: #111 !important;
    border: 1px solid #2a2a2a !important; border-radius: 12px !important;
  }
  .post-detail-page .publish-btn { flex: 0 0 auto !important; color:#fff !important; background:#2563eb !important; border-radius:12px !important; }
  .post-detail-page .verified-badge { flex: 0 0 18px !important; display:inline-flex !important; }
  .post-detail-page .post-repost-floats { z-index: 25 !important; }
  .post-detail-page .toast { z-index: 100001 !important; }
}

@media (max-width: 480px) {
  .mobile-nav { left: 8px !important; right: 8px !important; height: 66px !important; border-radius: 22px !important; }
  .mobile-nav svg { width: 20px !important; height: 20px !important; }
  .post-detail-page .center-column { padding-left: 10px !important; padding-right: 10px !important; }
  .post-detail-page .post-card { padding: 12px !important; }
  .post-detail-page .post-actions .action-btn { gap: 4px !important; font-size: 11px !important; }
}
'''

ICON_FALLBACK = r'''  function renderLionexIcons() {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      try { window.lucide.createIcons(); } catch (_) { /* inline fallback below */ }
    }
    const shapes = {
      "house": '<path d="m3 10 9-7 9 7"/><path d="M5 9v12h14V9"/><path d="M9 21v-7h6v7"/>',
      "clapperboard": '<path d="M4 4h16v16H4z"/><path d="M4 8h16"/><path d="m8 4 4 4"/><path d="m14 4 4 4"/>',
      "sparkles": '<path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3Z"/><path d="m19 14 1 3 3 1-3 1-1 3-1-3-3-1 3-1 1-3Z"/><path d="m5 2 .8 2.2L8 5l-2.2.8L5 8l-.8-2.2L2 5l2.2-.8L5 2Z"/>',
      "message-circle": '<path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z"/>',
      "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
      "heart": '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 21l7.8-7.5 1.1-1.1a5.5 5.5 0 0 0-.1-7.8Z"/>',
      "repeat-2": '<path d="m17 2 4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="m7 22-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
      "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
      "bookmark": '<path d="M6 4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18l-6-4-6 4Z"/>',
      "trash-2": '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="m19 6-1 14H6L5 6"/><path d="M10 11v5M14 11v5"/>',
      "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
      "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
      "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.2 7.8-2.1 6.3-6.3 2.1 2.1-6.3Z"/>',
      "trending-up": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
      "plus": '<path d="M12 5v14M5 12h14"/>',
      "x": '<path d="m18 6-12 12M6 6l12 12"/>',
      "video": '<rect x="3" y="5" width="13" height="14" rx="2"/><path d="m16 10 5-3v10l-5-3"/>',
      "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
      "ellipsis": '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
      "arrow-left": '<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
      "clapperboard": '<path d="M4 4h16v16H4z"/><path d="M4 8h16"/><path d="m8 4 4 4"/><path d="m14 4 4 4"/>'
    };
    document.querySelectorAll("i[data-lucide]").forEach((node) => {
      if (node.dataset.lionexIconReady === "true") return;
      const name = node.getAttribute("data-lucide");
      const paths = shapes[name];
      if (!paths) return;
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("width", "24"); svg.setAttribute("height", "24");
      svg.setAttribute("fill", "none"); svg.setAttribute("stroke", "currentColor");
      svg.setAttribute("stroke-width", "2"); svg.setAttribute("stroke-linecap", "round");
      svg.setAttribute("stroke-linejoin", "round"); svg.setAttribute("aria-hidden", "true");
      svg.innerHTML = paths;
      node.replaceWith(svg);
    });
  }
'''

try:
    # Validate source files before making any edits.
    for rel in ("templates/post.html", "templates/dashboard.html", "templates/reels.html", "templates/components/mobile_nav.html", "static/js/post_actions.js"):
        load(rel)

    # Attach the final CSS after each page's existing styles, so the mobile rules win.
    for rel in ("templates/post.html", "templates/dashboard.html", "templates/reels.html"):
        page = load(rel)
        href = "{{ url_for('static', filename='css/mobile_social_final.css') }}"
        if "css/mobile_social_final.css" not in page:
            if re.search(r"</head\s*>", page, flags=re.I) is None:
                raise RuntimeError(f"Could not find </head> in {rel}; no files have been written.")
            page = re.sub(r"</head\s*>", f'    <link rel="stylesheet" href="{href}">\n</head>', page, count=1, flags=re.I)
        stage(rel, page)

    # Tag only post detail so layout refinements do not change desktop/global page layout.
    post = load("templates/post.html")
    body_match = re.search(r"<body\b([^>]*)>", post, flags=re.I)
    if not body_match:
        raise RuntimeError("Could not find <body> in templates/post.html; no files have been written.")
    attrs = body_match.group(1)
    class_match = re.search(r"\bclass\s*=\s*([\"'])(.*?)\1", attrs, flags=re.I | re.S)
    if class_match:
        class_value = class_match.group(2)
        if "post-detail-page" not in class_value.split():
            replacement_attrs = attrs[:class_match.start(2)] + class_value + " post-detail-page" + attrs[class_match.end(2):]
            post = post[:body_match.start(1)] + replacement_attrs + post[body_match.end(1):]
    elif "post-detail-page" not in attrs:
        post = post[:body_match.start(1)] + attrs + ' class="post-detail-page"' + post[body_match.end(1):]

    if 'components/mobile_nav.html' not in post:
        if re.search(r"</body\s*>", post, flags=re.I) is None:
            raise RuntimeError("Could not find </body> in post.html to attach mobile nav; no files have been written.")
        post = re.sub(r"</body\s*>", '{% include "components/mobile_nav.html" %}\n</body>', post, count=1, flags=re.I)
    if 'static/js/post_actions.js' not in post:
        post = re.sub(r"</body\s*>", '<script src="{{ url_for(\'static\', filename=\'js/post_actions.js\') }}" defer></script>\n</body>', post, count=1, flags=re.I)

    # Guarantee the action row has actual icon placeholders, even if an earlier patch only inserted labels.
    action_start = post.find('<div class="post-actions">')
    if action_start < 0:
        raise RuntimeError("Could not find .post-actions in post.html; no files have been written.")
    action_end = post.find('</div>', action_start)
    if action_end < 0:
        raise RuntimeError("Could not find closing post action row in post.html; no files have been written.")
    current_actions = post[action_start:action_end + len('</div>')]
    if 'data-lucide="heart"' not in current_actions or 'data-lucide="repeat-2"' not in current_actions:
        indent_match = re.search(r"(?m)^([ \t]*)<div class=\"post-actions\">", post[action_start:])
        indent = indent_match.group(1) if indent_match else "            "
        action_markup = f'''<div class="post-actions">
{indent}    <button type="button" class="action-btn like-btn" onclick="likePost({{{{ post.id }}}})" aria-label="Like post">
{indent}        <i data-lucide="heart" id="heart-{{{{ post.id }}}}"></i><span id="likes-{{{{ post.id }}}}">{{{{ likes }}}}</span>
{indent}    </button>
{indent}    <a href="#comments" class="action-btn" aria-label="View comments"><i data-lucide="message-circle"></i><span>{{{{ comments|length }}}}</span></a>
{indent}    <button type="button" class="action-btn repost-btn" data-post-repost-button="{{{{ post.id }}}}" aria-label="Repost post" aria-pressed="false" onclick="togglePostRepost({{ post.id }}, this)"><i data-lucide="repeat-2"></i><span id="post-repost-count-{{{{ post.id }}}}">0</span></button>
{indent}    <button type="button" class="action-btn" onclick="sharePost({{ post.id }})" aria-label="Share post"><i data-lucide="send"></i><span>Share</span></button>
{indent}</div>'''
        post = post[:action_start] + action_markup + post[action_end + len('</div>'):]
    stage("templates/post.html", post)

    # Install a reliable inline SVG fallback in case the external Lucide CDN is blocked.
    js = load("static/js/post_actions.js")
    helper_marker = "function renderLionexIcons()"
    if helper_marker not in js:
        strict_anchor = '  "use strict";\n'
        if strict_anchor not in js:
            raise RuntimeError("Could not find the post-actions JavaScript initialization anchor; no files have been written.")
        js = js.replace(strict_anchor, strict_anchor + ICON_FALLBACK + "\n", 1)
    init_pattern = re.compile(r'(document\.addEventListener\("DOMContentLoaded",\s*\(\)\s*=>\s*\{\s*)if\s*\(window\.lucide\)\s*window\.lucide\.createIcons\(\);', re.S)
    js, num = init_pattern.subn(r'\1renderLionexIcons();', js, count=1)
    if num == 0 and "renderLionexIcons();" not in js:
        # Some variants format the listener differently; do not silently leave the fallback unused.
        direct_pattern = re.compile(r'document\.addEventListener\([\"\']DOMContentLoaded[\"\']\s*,\s*function\s*\(\)\s*\{\s*if\s*\(window\.lucide\)\s*window\.lucide\.createIcons\(\);', re.S)
        js, num = direct_pattern.subn(lambda m: m.group(0).replace("if (window.lucide) window.lucide.createIcons();", "renderLionexIcons();"), js, count=1)
    if "renderLionexIcons();" not in js:
        raise RuntimeError("Could not attach the icon fallback to DOMContentLoaded in post_actions.js; no files have been written.")
    stage("static/js/post_actions.js", js)

    # Add this stylesheet as a new file; no existing styles are overwritten.
    if "static/css/mobile_social_final.css" not in CHANGES:
        stage("static/css/mobile_social_final.css", CSS)

    # Stage and write everything only after all anchors validated.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = ROOT.parent / f"{ROOT.name}.ui-rollback-{stamp}"
    for rel, old in ORIGINALS.items():
        if old is None:
            continue
        dest = backup_root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
    for rel, content in CHANGES.items():
        dest = ROOT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")

    print("\nLionex final mobile UI follow-up applied.")
    print(f"Rollback copies: {backup_root}")
    print("Changed files:")
    for rel in sorted(CHANGES):
        print(f"  {rel}")
    print("\nNext: git diff --check && python3 -m py_compile run.py")
except Exception as exc:
    print(f"\nPATCH ABORTED (nothing written): {exc}", file=sys.stderr)
    sys.exit(2)
