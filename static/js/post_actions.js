/* Lionex post actions: reposts, share-to-DM, moderator actions. */
(() => {
  "use strict";
  function renderLionexIcons() {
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

  const MODERATOR = "ishendra_maheshwari";
  const token = () => document.querySelector('meta[name="csrf-token"]')?.content
    || document.querySelector('input[name="csrf_token"]')?.value || "";
  const headers = () => {
    const h = {"Content-Type": "application/json"};
    if (token()) h["X-CSRFToken"] = token();
    return h;
  };
  function toast(message) {
    let el = document.getElementById("toast");
    if (!el) {
      el = document.createElement("div"); el.id = "toast"; el.className = "toast";
      document.body.appendChild(el);
    }
    el.textContent = message; el.classList.add("show");
    clearTimeout(el._hideTimer);
    el._hideTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }
  function safeText(value) { return String(value ?? ""); }
  function avatarURL(raw) {
    const value = safeText(raw).trim();
    if (!value) return "";
    if (/^https?:\/\//i.test(value) || value.startsWith("/")) return value;
    if (value.startsWith("static/")) return "/" + value;
    if (value.startsWith("uploads/")) return "/static/" + value;
    return "/static/uploads/" + value.replace(/^\/+/, "");
  }
  function dismissTray(tray) {
    if (!tray) return;
    tray.hidden = true; tray.classList.remove("visible"); tray.dataset.dismissed = "true";
  }
  function renderReposters(postId, count, reposters) {
    document.querySelectorAll(`.post-repost-floats[data-post-id="${postId}"]`).forEach((tray) => {
      tray.replaceChildren();
      tray.dataset.count = String(count || 0);
      if (!count || !reposters?.length) { tray.hidden = true; tray.classList.remove("visible"); return; }
      const label = document.createElement("span"); label.className = "repost-floats-label";
      label.textContent = "Reposted by"; tray.appendChild(label);
      reposters.slice(0, 3).forEach((person) => {
        const a = document.createElement("span"); a.className = "repost-avatar";
        a.title = safeText(person.name || person.username);
        const src = avatarURL(person.profile_pic);
        if (src) {
          const img = document.createElement("img"); img.src = src; img.alt = safeText(person.name || person.username);
          img.loading = "lazy"; img.onerror = () => { img.remove(); a.textContent = safeText(person.username).slice(0, 1).toUpperCase(); };
          a.appendChild(img);
        } else { a.textContent = safeText(person.username).slice(0, 1).toUpperCase(); }
        tray.appendChild(a);
      });
      if (count > 3) { const more = document.createElement("span"); more.className = "repost-avatar repost-avatar-more"; more.textContent = `+${count - 3}`; tray.appendChild(more); }
      const hint = document.createElement("span"); hint.className = "repost-floats-dismiss-hint"; hint.textContent = "Tap to dismiss"; tray.appendChild(hint);
      tray.hidden = false; tray.classList.add("visible"); tray.dataset.dismissed = "false";
    });
  }
  window.likePost = async function(postId) {
    const button = document.querySelector(`#post-${postId} .like-btn`) || document.querySelector(`.like-btn[onclick*="${postId}"]`);
    try {
      const response = await fetch("/like-post", {
        method: "POST", credentials: "same-origin", headers: headers(),
        body: JSON.stringify({post_id: Number(postId)})
      });
      const data = await response.json();
      if (!response.ok || data.error) throw new Error(data.error || "Like update failed");
      const count = document.getElementById(`likes-${postId}`);
      if (count && data.likes !== undefined) count.textContent = String(data.likes);
      if (button) {
        button.classList.toggle("liked", Boolean(data.liked));
        button.setAttribute("aria-pressed", String(Boolean(data.liked)));
        const icon = button.querySelector("svg");
        if (icon) icon.style.fill = data.liked ? "currentColor" : "none";
      }
    } catch (error) { toast(error.message || "Could not update like"); }
  };
  window.togglePostSave = async function(postId, button) {
    if (!button || button.dataset.busy === "true") return;
    button.dataset.busy = "true";
    try {
      const response = await fetch(`/api/posts/${postId}/save`, {
        method: "POST", credentials: "same-origin", headers: headers(), body: "{}"
      });
      const data = await response.json();
      if (!response.ok || !data.ok) throw new Error(data.error || "Bookmark update failed");
      document.querySelectorAll(`[data-post-save-button="${postId}"]`).forEach((btn) => {
        btn.classList.toggle("saved", Boolean(data.saved));
        btn.setAttribute("aria-pressed", String(Boolean(data.saved)));
        btn.setAttribute("aria-label", data.saved ? "Remove bookmark" : "Save post");
        const icon = btn.querySelector("svg");
        if (icon) icon.style.fill = data.saved ? "currentColor" : "none";
      });
      toast(data.saved ? "Post saved" : "Bookmark removed");
    } catch (error) {
      toast(error.message || "Could not update bookmark");
    } finally {
      button.dataset.busy = "false";
    }
  };

  async function loadRepostState(postId) {
    try {
      const response = await fetch(`/api/posts/${postId}/reposters`, {credentials: "same-origin"});
      const data = await response.json(); if (!response.ok || !data.ok) return;
      const count = document.getElementById(`post-repost-count-${postId}`);
      if (count) count.textContent = String(data.count);
      document.querySelectorAll(`[data-post-repost-button="${postId}"]`).forEach((btn) => {
        btn.classList.toggle("active", Boolean(data.reposted));
        btn.setAttribute("aria-pressed", String(Boolean(data.reposted)));
      });
      renderReposters(postId, data.count, data.reposters);
    } catch (error) { console.debug("Repost state unavailable", error); }
  }
  window.togglePostRepost = async function(postId, button) {
    if (!button || button.dataset.busy === "true") return;
    button.dataset.busy = "true";
    try {
      const response = await fetch(`/api/posts/${postId}/repost`, {
        method: "POST", credentials: "same-origin", headers: headers(), body: "{}"
      });
      const data = await response.json();
      if (!response.ok || !data.ok) throw new Error(data.error || "Repost failed");
      document.querySelectorAll(`[data-post-repost-button="${postId}"]`).forEach((btn) => {
        btn.classList.toggle("active", data.reposted); btn.setAttribute("aria-pressed", String(data.reposted));
      });
      const count = document.getElementById(`post-repost-count-${postId}`);
      if (count) count.textContent = String(data.count);
      renderReposters(postId, data.count, data.reposters);
      toast(data.reposted ? "Post reposted" : "Repost removed");
      if (window.lucide) window.lucide.createIcons();
    } catch (error) { toast(error.message || "Could not repost this post"); }
    finally { button.dataset.busy = "false"; }
  };

  let shareModal;
  function ensureShareModal() {
    if (shareModal) return shareModal;
    shareModal = document.createElement("div"); shareModal.id = "lionex-post-share-modal"; shareModal.className = "lionex-share-backdrop"; shareModal.hidden = true;
    shareModal.innerHTML = `
      <section class="lionex-share-dialog" role="dialog" aria-modal="true" aria-labelledby="lionex-share-title">
        <div class="lionex-share-head"><div><p class="lionex-share-eyebrow">LIONEX</p><h2 id="lionex-share-title">Share post</h2><p class="lionex-share-subtitle">Send this post privately or copy its link.</p></div><button type="button" class="lionex-share-close" aria-label="Close">×</button></div>
        <div class="lionex-share-link-row"><input class="lionex-share-link" readonly aria-label="Post link"><button type="button" class="lionex-copy-link">Copy link</button></div>
        <label class="lionex-share-search-wrap"><span>Find a friend</span><input class="lionex-share-search" type="search" placeholder="Search connections..."></label>
        <div class="lionex-share-recipient-list" aria-live="polite"><p class="lionex-share-empty">Loading connections…</p></div>
        <div class="lionex-share-footer"><span class="lionex-share-selected-count">0 selected</span><button type="button" class="lionex-share-send" disabled>Send in DM</button></div>
        <p class="lionex-share-status" role="status"></p>
      </section>`;
    document.body.appendChild(shareModal);
    shareModal.querySelector(".lionex-share-close").addEventListener("click", closeShareModal);
    shareModal.addEventListener("click", (event) => { if (event.target === shareModal) closeShareModal(); });
    shareModal.querySelector(".lionex-share-search").addEventListener("input", filterRecipients);
    shareModal.querySelector(".lionex-copy-link").addEventListener("click", copyShareLink);
    shareModal.querySelector(".lionex-share-send").addEventListener("click", sendPostToRecipients);
    document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeShareModal(); });
    return shareModal;
  }
  let activePostId = null, recipients = [];
  function closeShareModal() { if (shareModal) { shareModal.hidden = true; document.body.classList.remove("lionex-share-open"); } }
  function showShareStatus(message, isError = false) {
    if (!shareModal) return;
    const status = shareModal.querySelector(".lionex-share-status"); status.textContent = message; status.classList.toggle("error", isError);
  }
  function updateSelected() {
    if (!shareModal) return;
    const selected = shareModal.querySelectorAll(".lionex-share-recipient input:checked").length;
    shareModal.querySelector(".lionex-share-selected-count").textContent = `${selected} selected`;
    shareModal.querySelector(".lionex-share-send").disabled = selected === 0;
  }
  function filterRecipients() {
    const q = shareModal.querySelector(".lionex-share-search").value.trim().toLowerCase();
    shareModal.querySelectorAll(".lionex-share-recipient").forEach((row) => { row.hidden = !row.dataset.search.includes(q); });
  }
  async function copyText(text) {
    try { if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; } } catch (_) {}
    const input = document.createElement("textarea"); input.value = text; input.style.position = "fixed"; input.style.opacity = "0"; document.body.appendChild(input); input.select();
    let ok = false; try { ok = document.execCommand("copy"); } catch (_) {} input.remove(); return ok;
  }
  async function copyShareLink() {
    const link = shareModal.querySelector(".lionex-share-link").value;
    if (await copyText(link)) showShareStatus("Link copied to clipboard.");
    else { shareModal.querySelector(".lionex-share-link").focus(); shareModal.querySelector(".lionex-share-link").select(); showShareStatus("Copying is unavailable here. Select and copy the link.", true); }
  }
  window.sharePost = async function(postId) {
    activePostId = Number(postId);
    const modal = ensureShareModal();
    const link = `${window.location.origin}/post/${activePostId}`;
    modal.querySelector(".lionex-share-link").value = link;
    modal.querySelector(".lionex-share-search").value = "";
    modal.querySelector(".lionex-share-recipient-list").innerHTML = '<p class="lionex-share-empty">Loading connections…</p>';
    modal.querySelector(".lionex-share-status").textContent = "";
    modal.hidden = false; document.body.classList.add("lionex-share-open");
    try {
      const response = await fetch("/api/post-share-recipients", {credentials: "same-origin"});
      const data = await response.json(); if (!response.ok || !data.ok) throw new Error(data.error || "Could not load connections");
      recipients = data.recipients || [];
      const list = modal.querySelector(".lionex-share-recipient-list"); list.replaceChildren();
      if (!recipients.length) { list.innerHTML = '<p class="lionex-share-empty">No accepted Lionex connections found yet.</p>'; updateSelected(); return; }
      recipients.forEach((person) => {
        const row = document.createElement("label"); row.className = "lionex-share-recipient";
        row.dataset.search = `${person.name || ""} ${person.username || ""}`.toLowerCase();
        const pic = avatarURL(person.profile_pic);
        const avatarWrap = document.createElement("span"); avatarWrap.className = "lionex-share-avatar";
        if (pic) {
          const img = document.createElement("img"); img.src = pic; img.alt = ""; img.loading = "lazy";
          img.onerror = () => { img.remove(); avatarWrap.textContent = safeText(person.username).slice(0, 1).toUpperCase(); };
          avatarWrap.appendChild(img);
        } else { avatarWrap.textContent = safeText(person.username).slice(0, 1).toUpperCase(); }
        const personWrap = document.createElement("span"); personWrap.className = "lionex-share-person";
        const strong = document.createElement("strong"); strong.textContent = person.name || person.username;
        const small = document.createElement("small"); small.textContent = `@${person.username}`;
        personWrap.append(strong, small);
        const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.value = person.username;
        checkbox.addEventListener("change", updateSelected);
        row.append(avatarWrap, personWrap, checkbox);
        list.appendChild(row);
      });
      updateSelected(); filterRecipients();
    } catch (error) { modal.querySelector(".lionex-share-recipient-list").innerHTML = '<p class="lionex-share-empty">Could not load connections. Try again.</p>'; showShareStatus(error.message, true); }
  };
  async function sendPostToRecipients() {
    if (!activePostId) return;
    const selected = [...shareModal.querySelectorAll(".lionex-share-recipient input:checked")].map((el) => el.value);
    if (!selected.length) return;
    const button = shareModal.querySelector(".lionex-share-send"); button.disabled = true; button.textContent = "Sending…";
    try {
      const response = await fetch(`/api/posts/${activePostId}/share`, {method: "POST", credentials: "same-origin", headers: headers(), body: JSON.stringify({recipients: selected})});
      const data = await response.json(); if (!response.ok || !data.ok) throw new Error(data.error || "Unable to send post");
      showShareStatus(`Post sent to ${data.sent.length} friend${data.sent.length === 1 ? "" : "s"}.`); toast("Post forwarded in Lionex DM");
      setTimeout(closeShareModal, 900);
    } catch (error) { showShareStatus(error.message || "Could not send post", true); }
    finally { button.textContent = "Send in DM"; updateSelected(); }
  }

  window.deleteReelAsModerator = async function(reelId, button) {
    if (document.body.dataset.currentUser !== MODERATOR && !document.querySelector('[data-moderator="true"]')) { toast("Moderator permission required"); return; }
    if (!window.confirm("Delete this reel for everyone? This hides it from Lionex.")) return;
    try {
      const response = await fetch(`/moderator/delete-reel/${reelId}`, {method: "POST", credentials: "same-origin", headers: headers(), body: "{}"});
      const data = await response.json(); if (!response.ok || !data.ok) throw new Error(data.error || "Delete failed");
      button?.closest(".reel")?.remove(); toast("Reel deleted for everyone");
    } catch (error) { toast(error.message || "Could not delete reel"); }
  };

  document.addEventListener("click", (event) => {
    const tray = event.target.closest?.(".post-repost-floats");
    if (tray) { dismissTray(tray); event.preventDefault(); return; }
    if (!event.target.closest?.(".post-repost-floats")) {
      document.querySelectorAll(".post-repost-floats.visible").forEach((el) => dismissTray(el));
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    renderLionexIcons();
    document.querySelectorAll('.post-card[id^="post-"]').forEach((card) => {
      const id = Number(card.id.slice(5)); if (Number.isInteger(id) && id > 0) loadRepostState(id);
    });
    document.querySelectorAll(".post-repost-floats").forEach((tray) => { tray.tabIndex = 0; tray.setAttribute("role", "button"); tray.setAttribute("aria-label", "Reposters; activate to dismiss"); });
  });
})();
