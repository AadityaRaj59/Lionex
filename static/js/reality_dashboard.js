/* Lionex Reality — dashboard (project list + creation). No innerHTML with user data. */
(function () {
    "use strict";

    const grid = document.getElementById("project-grid");
    const dialog = document.getElementById("new-project-dialog");
    const form = document.getElementById("new-project-form");
    const errorBox = document.getElementById("new-project-error");
    const archivedToggle = document.getElementById("show-archived");

    const STATUS_LABELS = {
        draft: "Draft", processing: "Processing", ready: "Ready", failed: "Failed", archived: "Archived",
    };

    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined && text !== null) node.textContent = text;
        return node;
    }

    async function api(url, options) {
        const response = await fetch(url, Object.assign({ credentials: "same-origin" }, options || {}));
        let body = {};
        try { body = await response.json(); } catch (e) { /* non-JSON */ }
        if (!response.ok) {
            const error = new Error(body.error || `Request failed (${response.status})`);
            error.status = response.status;
            throw error;
        }
        return body;
    }

    function relativeTime(iso) {
        const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
        if (seconds < 60) return "just now";
        if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`;
        if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`;
        return new Date(iso).toLocaleDateString();
    }

    function renderProjects(projects) {
        grid.replaceChildren();
        if (!projects.length) {
            const empty = el("div", "empty-state");
            empty.append(el("i", "fa-solid fa-cube"), el("p", null, "No projects yet. Create one to upload photos or a walkthrough video."));
            grid.append(empty);
            return;
        }
        for (const project of projects) {
            const card = el("a", "project-card");
            card.href = `/reality/projects/${encodeURIComponent(project.id)}`;
            const top = el("div", "project-card-top");
            top.append(el("span", `status-pill status-${project.status}`, STATUS_LABELS[project.status] || project.status));
            top.append(el("span", "muted", project.space_type.replace(/_/g, " ")));
            card.append(top, el("h3", null, project.title));
            if (project.description) card.append(el("p", "project-desc", project.description));
            const meta = el("div", "project-meta");
            meta.append(
                el("span", null, `${project.source_count || 0} source file${project.source_count === 1 ? "" : "s"}`),
                el("span", null, `rev ${project.revision_number || 1}`),
                el("span", null, relativeTime(project.updated_at)),
            );
            card.append(meta);
            grid.append(card);
        }
    }

    async function loadProjects() {
        try {
            const body = await api(`/reality/api/projects${archivedToggle.checked ? "?archived=1" : ""}`);
            renderProjects(body.projects);
        } catch (error) {
            grid.replaceChildren(el("div", "empty-state error", error.message));
        }
    }

    async function loadStatus() {
        try {
            const body = await api("/reality/api/status");
            if (!body.providers.length) {
                document.getElementById("provider-banner-text").textContent =
                    "3D reconstruction providers are not connected yet. You can create projects, upload and check captures, " +
                    "and design with the furniture catalog. Reconstruction jobs will report that a provider is pending.";
                document.getElementById("provider-banner").hidden = false;
            }
        } catch (e) { /* status is informational */ }
    }

    function openDialog(start) {
        form.reset();
        form.elements.start.value = start || "";
        errorBox.textContent = "";
        dialog.showModal();
        form.elements.title.focus();
    }

    document.getElementById("new-project-btn").addEventListener("click", () => openDialog(""));
    document.getElementById("new-project-cancel").addEventListener("click", () => dialog.close());
    document.querySelectorAll("[data-start]").forEach((node) => {
        node.addEventListener("click", (event) => { event.preventDefault(); openDialog(node.dataset.start); });
    });
    archivedToggle.addEventListener("change", loadProjects);

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        errorBox.textContent = "";
        const submit = form.querySelector("[type=submit]");
        submit.disabled = true;
        try {
            const body = await api("/reality/api/projects", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    title: form.elements.title.value,
                    space_type: form.elements.space_type.value,
                    description: form.elements.description.value,
                }),
            });
            const start = form.elements.start.value;
            window.location.href = `/reality/projects/${encodeURIComponent(body.project.id)}${start ? "#" + start : ""}`;
        } catch (error) {
            errorBox.textContent = error.message;
            submit.disabled = false;
        }
    });

    loadProjects();
    loadStatus();
})();
