/* Lionex local AI-media result badges. This script sends only a local media path to Lionex. */
(() => {
  "use strict";
  const SELECTOR = [
    ".post-media-wrapper img[src]",
    ".post-media-wrapper video[src]",
    ".post-media-wrapper video source[src]",
    ".post-media img[src]",
    ".post-media video source[src]",
    ".reel-video-container video[src]",
    ".reel-video-container video source[src]",
    ".pulse-media img[src]",
    ".pulse-media video[src]",
    ".pulse-media video source[src]"
  ].join(",");
  const seen = new Map();
  let pollCount = 0;

  function mediaPath(element) {
    const raw = element.currentSrc || element.src || element.getAttribute("src");
    if (!raw) return null;
    try {
      const url = new URL(raw, window.location.origin);
      if (url.origin !== window.location.origin || !url.pathname.startsWith("/static/uploads/")) return null;
      return url.pathname;
    } catch (_) { return null; }
  }

  function targetFor(element) {
    return element.closest(".post-media-wrapper, .post-media, .reel-video-container, .pulse-media")
      || element.closest(".post-card, .pulse-card, article")
      || element.parentElement;
  }

  function ensureBadge(target, path) {
    let badge = target.querySelector(`.lionex-ai-media-badge[data-media-path="${CSS.escape(path)}"]`);
    if (!badge) {
      badge = document.createElement("span");
      badge.className = "lionex-ai-media-badge is-pending";
      badge.dataset.mediaPath = path;
      badge.setAttribute("role", "status");
      badge.textContent = "AI check pending";
      target.appendChild(badge);
    }
    return badge;
  }

  function renderBadge(badge, data) {
    if (!data || data.status === "not_checked") { badge.remove(); return false; }
    let text = "AI check pending";
    let state = "is-pending";
    if (data.status === "pending" || data.status === "analyzing") {
      text = data.status === "analyzing" ? "AI check running" : "AI check queued";
    } else if (data.status === "error") {
      text = "AI check inconclusive"; state = "is-inconclusive";
    } else if (data.status === "complete") {
      const label = data.label || data.result?.label;
      if (label === "verified_ai_provenance") { text = "AI provenance verified"; state = "is-ai"; }
      else if (label === "likely_ai_generated") { text = "Likely AI-generated"; state = "is-ai"; }
      else if (label === "no_ai_evidence") { text = "No AI evidence detected"; state = "is-clear"; }
      else { text = "AI check inconclusive"; state = "is-inconclusive"; }
      const confidence = Number(data.confidence);
      if ((label === "likely_ai_generated" || label === "no_ai_evidence") && Number.isFinite(confidence) && confidence >= 0 && confidence <= 1) {
        text += ` · ${Math.round(confidence * 100)}%`;
      }
    }
    badge.textContent = text;
    badge.classList.remove("is-pending", "is-ai", "is-clear", "is-inconclusive");
    badge.classList.add(state);
    badge.title = "Automated local analysis is probabilistic evidence, not proof.";
    return data.status === "pending" || data.status === "analyzing";
  }

  async function checkElement(element) {
    const path = mediaPath(element);
    if (!path) return false;
    const target = targetFor(element);
    if (!target) return false;
    const key = `${path}::${target.dataset.aiAnalysisTarget || (target.dataset.aiAnalysisTarget = String(seen.size + 1))}`;
    let entry = seen.get(key);
    if (!entry) {
      entry = { target, path, badge: ensureBadge(target, path), pending: true };
      seen.set(key, entry);
    }
    try {
      const response = await fetch(`/api/ai-media/status?media_url=${encodeURIComponent(path)}`, {
        credentials: "same-origin",
        cache: "no-store",
        headers: { Accept: "application/json" }
      });
      if (!response.ok) return false;
      const data = await response.json();
      entry.pending = renderBadge(entry.badge, data);
      return entry.pending;
    } catch (_) { return false; }
  }

  async function scanAll() {
    const elements = [...document.querySelectorAll(SELECTOR)];
    if (!elements.length) return;
    const results = await Promise.all(elements.map(checkElement));
    if (results.some(Boolean) && pollCount < 8) {
      pollCount += 1;
      window.setTimeout(scanAll, 3500);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", scanAll, { once: true });
  else scanAll();
})();
