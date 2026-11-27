/* Lionex Reality — project workspace.
 *
 * Every edit is sent to the server as validated scene operations against the
 * revision being viewed (optimistic concurrency). The viewer only renders
 * the server's scene; it never edits it locally first.
 * User-provided text is always inserted with textContent, never innerHTML.
 */
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { TransformControls } from "three/addons/controls/TransformControls.js";
import { PointerLockControls } from "three/addons/controls/PointerLockControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { PLYLoader } from "three/addons/loaders/PLYLoader.js";

const PROJECT_ID = document.body.dataset.projectId;
const API = `/reality/api/projects/${encodeURIComponent(PROJECT_ID)}`;
const $ = (id) => document.getElementById(id);

const state = {
    project: null, revision: null, assets: new Map(), catalog: null,
    selectedId: null, jobs: [], limits: null, proposal: null, busy: false,
};

// ------------------------------------------------------------------ utils

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
}

function icon(name) { return el("i", name); }

async function api(url, options = {}) {
    const response = await fetch(url, { credentials: "same-origin", ...options });
    let body = {};
    try { body = await response.json(); } catch (e) { /* not JSON */ }
    if (!response.ok) {
        const error = new Error(body.error || `Request failed (${response.status})`);
        Object.assign(error, { status: response.status, body });
        throw error;
    }
    return body;
}

function postJSON(url, data) {
    return api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data || {}) });
}

let toastTimer;
function toast(message, kind = "info") {
    const node = $("toast");
    node.textContent = message;
    node.className = `toast toast-${kind}`;
    node.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { node.hidden = true; }, 4500);
}

function setSaveState(text) { $("save-state").textContent = text; }
const deg = (r) => Math.round(THREE.MathUtils.radToDeg(r) * 10) / 10;
const rad = (d) => THREE.MathUtils.degToRad(d);
const round = (v) => Math.round(v * 1000) / 1000;
const labelOf = (id) => (id || "").replace(/_/g, " ");

// ----------------------------------------------------------------- viewer

class Viewer {
    constructor(canvas, container) {
        this.container = container;
        try {
            this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
        } catch (e) {
            $("webgl-error").hidden = false;
            this.renderer = null;
            return;
        }
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        this.renderer.shadowMap.enabled = true;
        this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0x0b0b0d);
        this.camera = new THREE.PerspectiveCamera(55, 1, 0.05, 2000);
        this.camera.position.set(6, 5, 7);

        this.orbit = new OrbitControls(this.camera, canvas);
        this.orbit.enableDamping = true;
        this.orbit.target.set(0, 0.8, 0);

        this.transform = new TransformControls(this.camera, canvas);
        this.transform.setSize(0.8);
        this.transform.addEventListener("dragging-changed", (e) => {
            this.orbit.enabled = !e.value;
            if (!e.value && this.onTransformEnd && this.transform.object) this.onTransformEnd(this.transform.object);
        });
        this.scene.add(this.transform.getHelper());

        this.walk = new PointerLockControls(this.camera, document.body);
        this.walk.addEventListener("unlock", () => this.exitWalk());
        this.keys = new Set();

        this.groups = { room: new THREE.Group(), env: new THREE.Group(), objects: new THREE.Group(), lights: new THREE.Group() };
        Object.values(this.groups).forEach((g) => this.scene.add(g));
        this.grid = new THREE.GridHelper(40, 40, 0x3a3a40, 0x1f1f24);
        this.scene.add(this.grid);

        this.loader = new GLTFLoader();
        this.plyLoader = new PLYLoader();
        this.modelCache = new Map();
        this.objectNodes = new Map();
        this.raycaster = new THREE.Raycaster();
        this.pointer = new THREE.Vector2();
        this.clock = new THREE.Clock();

        let downAt = null;
        canvas.addEventListener("pointerdown", (e) => { downAt = [e.clientX, e.clientY]; });
        canvas.addEventListener("pointerup", (e) => {
            if (!downAt || this.walking) return;
            const moved = Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]);
            if (moved < 4 && !this.transform.dragging) this.pick(e);
        });
        new ResizeObserver(() => this.resize()).observe(container);
        this.resize();
        this.renderer.setAnimationLoop(() => this.tick());
    }

    get ok() { return Boolean(this.renderer); }

    resize() {
        if (!this.renderer) return;
        const { clientWidth: w, clientHeight: h } = this.container;
        this.renderer.setSize(w, h, false);
        this.camera.aspect = w / Math.max(h, 1);
        this.camera.updateProjectionMatrix();
    }

    tick() {
        const dt = Math.min(this.clock.getDelta(), 0.1);
        if (this.walking) {
            const speed = (this.keys.has("ShiftLeft") ? 3.2 : 1.6) * dt;
            if (this.keys.has("KeyW")) this.walk.moveForward(speed);
            if (this.keys.has("KeyS")) this.walk.moveForward(-speed);
            if (this.keys.has("KeyA")) this.walk.moveRight(-speed);
            if (this.keys.has("KeyD")) this.walk.moveRight(speed);
            this.camera.position.y = 1.6;
        } else {
            this.orbit.update();
        }
        this.renderer.render(this.scene, this.camera);
    }

    material(materials, id) {
        const def = (id && materials[id]) || { color: "#BDBDBD", roughness: 0.7, metalness: 0 };
        const mat = new THREE.MeshStandardMaterial({
            color: new THREE.Color(def.color), roughness: def.roughness, metalness: def.metalness,
        });
        if (/glass|crystal/.test(id || "")) { mat.transparent = true; mat.opacity = 0.55; }
        return mat;
    }

    clear(group) {
        group.traverse((node) => {
            if (node.geometry && !node.userData.sharedGeometry) node.geometry.dispose();
            if (node.material && !node.userData.sharedMaterial) {
                (Array.isArray(node.material) ? node.material : [node.material]).forEach((m) => m.dispose());
            }
        });
        group.clear();
    }

    async render(doc, assets) {
        if (!this.ok) return;
        const selected = this.transform.object ? this.transform.object.userData.objectId : null;
        this.transform.detach();
        ["room", "objects", "lights"].forEach((k) => this.clear(this.groups[k]));
        this.objectNodes.clear();
        this.renderRoom(doc);
        this.renderLights(doc);
        for (const obj of doc.objects) this.renderObject(obj, doc, assets);
        await this.renderEnvironment(doc, assets);
        if (selected && this.objectNodes.has(selected)) this.select(selected, false);
    }

    renderRoom(doc) {
        const dims = doc.space.dimensions;
        const floorMat = this.material(doc.materials, doc.surfaces.floor.material);
        if (!dims) {
            const floor = new THREE.Mesh(new THREE.CircleGeometry(12, 64), floorMat);
            floor.rotation.x = -Math.PI / 2;
            floor.receiveShadow = true;
            floor.position.y = -0.001;
            this.groups.room.add(floor);
            this.grid.visible = true;
            return;
        }
        this.grid.visible = false;
        const { width: w, depth: d, height: h } = dims;
        const floor = new THREE.Mesh(new THREE.PlaneGeometry(w, d), floorMat);
        floor.rotation.x = -Math.PI / 2;
        floor.receiveShadow = true;
        const wallMat = this.material(doc.materials, doc.surfaces.walls.material);
        wallMat.side = THREE.BackSide;
        const walls = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wallMat);
        walls.position.y = h / 2;
        walls.receiveShadow = true;
        const ceilMat = this.material(doc.materials, doc.surfaces.ceiling.material);
        ceilMat.side = THREE.BackSide;
        const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(w, d), ceilMat);
        ceiling.rotation.x = -Math.PI / 2;
        ceiling.position.y = h;
        this.groups.room.add(floor, walls, ceiling);
    }

    renderLights(doc) {
        for (const light of doc.lights) {
            const color = new THREE.Color(light.color);
            let node;
            if (light.type === "ambient") node = new THREE.AmbientLight(color, light.intensity);
            else if (light.type === "directional") {
                node = new THREE.DirectionalLight(color, light.intensity);
                node.castShadow = true;
                node.shadow.mapSize.set(1024, 1024);
            } else if (light.type === "spot") {
                node = new THREE.SpotLight(color, light.intensity, light.range || 0, rad(light.angle_deg || 45));
            } else {
                node = new THREE.PointLight(color, light.intensity, light.range || 0);
            }
            node.position.fromArray(light.position);
            this.groups.lights.add(node);
        }
    }

    renderObject(obj, doc, assets) {
        const group = new THREE.Group();
        group.userData.objectId = obj.id;
        const t = obj.transform;
        group.position.fromArray(t.position);
        group.rotation.set(rad(t.rotation_deg[0]), rad(t.rotation_deg[1]), rad(t.rotation_deg[2]));
        group.scale.fromArray(t.scale);
        const size = obj.size || [0.5, 0.5, 0.5];
        const asset = obj.asset_id ? assets.get(obj.asset_id) : null;
        if (asset) {
            this.loadModel(asset).then((model) => {
                if (!model) return;
                const clone = model.clone(true);
                clone.traverse((n) => { if (n.isMesh) { n.castShadow = true; n.userData.objectId = obj.id; n.userData.sharedGeometry = true; n.userData.sharedMaterial = true; } });
                group.add(clone);
            });
        } else if (this.catalogModels && this.catalogModels.get(obj.catalog_id)?.model_url) {
            // Real catalog model (Kenney Furniture Kit, CC0) fitted to the catalog size.
            const item = this.catalogModels.get(obj.catalog_id);
            const pick = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[1], size[2]),
                new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }));
            pick.position.y = size[1] / 2;
            pick.userData.objectId = obj.id;
            group.add(pick);
            const override = obj.material && obj.material !== item.material ? this.material(doc.materials, obj.material) : null;
            this.loadUrl(item.model_url).then((model) => {
                if (!model) return;
                group.add(this.fitModel(model, size, obj.id, override));
            });
        } else {
            const mesh = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[1], size[2]), this.material(doc.materials, obj.material));
            mesh.position.y = size[1] / 2;
            mesh.castShadow = true;
            mesh.receiveShadow = true;
            mesh.userData.objectId = obj.id;
            const edges = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry),
                new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 }));
            edges.position.copy(mesh.position);
            group.add(mesh, edges);
        }
        this.groups.objects.add(group);
        this.objectNodes.set(obj.id, group);
    }

    loadUrl(url) {
        if (!this.modelCache.has(url)) {
            this.modelCache.set(url, this.loader.loadAsync(url)
                .then((gltf) => gltf.scene)
                .catch(() => null)); // falls back to the invisible pick box only
        }
        return this.modelCache.get(url);
    }

    /** Clone a model, scale it per axis to exactly `size` (W×H×D m) and put its base centre at the origin. */
    fitModel(model, size, objectId, overrideMaterial) {
        const clone = model.clone(true);
        clone.updateMatrixWorld(true);
        const raw = new THREE.Box3().setFromObject(clone).getSize(new THREE.Vector3());
        clone.scale.multiply(new THREE.Vector3(
            size[0] / Math.max(raw.x, 1e-4), size[1] / Math.max(raw.y, 1e-4), size[2] / Math.max(raw.z, 1e-4)));
        clone.updateMatrixWorld(true);
        const box = new THREE.Box3().setFromObject(clone);
        const centre = box.getCenter(new THREE.Vector3());
        clone.position.sub(new THREE.Vector3(centre.x, box.min.y, centre.z));
        clone.traverse((node) => {
            if (!node.isMesh) return;
            node.castShadow = true;
            node.receiveShadow = true;
            node.userData.objectId = objectId;
            node.userData.sharedGeometry = true; // owned by the cached source model
            if (overrideMaterial) node.material = overrideMaterial;
            node.userData.sharedMaterial = !overrideMaterial; // source materials are shared; overrides are per object
        });
        return clone;
    }

    loadModel(asset) {
        if (!this.modelCache.has(asset.id)) {
            this.modelCache.set(asset.id, this.loader.loadAsync(asset.download_url)
                .then((gltf) => gltf.scene)
                .catch(() => { toast(`Could not load 3D model ${asset.original_name || asset.id}`, "error"); return null; }));
        }
        return this.modelCache.get(asset.id);
    }

    async renderEnvironment(doc, assets) {
        const env = doc.environment;
        const key = `${env.mesh_asset_id}|${env.splat_asset_id}`;
        if (this.envKey === key) return;
        this.envKey = key;
        this.clear(this.groups.env);
        const mesh = env.mesh_asset_id && assets.get(env.mesh_asset_id);
        if (mesh) {
            const model = await this.loadModel(mesh);
            if (model) this.groups.env.add(model.clone(true));
        }
        const splat = env.splat_asset_id && assets.get(env.splat_asset_id);
        if (splat && !mesh) {
            try {
                const geometry = await this.plyLoader.loadAsync(splat.download_url);
                const points = new THREE.Points(geometry, new THREE.PointsMaterial({
                    size: 0.01, vertexColors: geometry.hasAttribute("color") }));
                this.groups.env.add(points);
            } catch (e) {
                toast("Could not load the reconstructed point data.", "error");
            }
        }
    }

    pick(event) {
        const rect = this.renderer.domElement.getBoundingClientRect();
        this.pointer.set(((event.clientX - rect.left) / rect.width) * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
        this.raycaster.setFromCamera(this.pointer, this.camera);
        const hit = this.raycaster.intersectObjects(this.groups.objects.children, true).find((h) => h.object.userData.objectId);
        if (this.onPick) this.onPick(hit ? hit.object.userData.objectId : null);
    }

    select(id, notify = true) {
        const node = id && this.objectNodes.get(id);
        if (node) this.transform.attach(node); else this.transform.detach();
        if (notify && this.onPick) this.onPick(id || null);
    }

    setLocked(locked) { this.transform.enabled = !locked; }
    setMode(mode) { this.transform.setMode(mode); }

    floorTarget() { return [round(this.orbit.target.x), 0, round(this.orbit.target.z)]; }

    frame() {
        const box = new THREE.Box3();
        const content = [this.groups.objects, this.groups.env].filter((g) => g.children.length);
        (content.length ? content : [this.groups.room]).forEach((g) => box.expandByObject(g));
        if (box.isEmpty()) box.setFromCenterAndSize(new THREE.Vector3(0, 1, 0), new THREE.Vector3(6, 2, 6));
        const center = box.getCenter(new THREE.Vector3());
        const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 2);
        const distance = radius / Math.sin(THREE.MathUtils.degToRad(this.camera.fov / 2)) * 1.25;
        this.orbit.target.copy(center);
        this.camera.position.copy(center).add(new THREE.Vector3(1, 0.8, 1).normalize().multiplyScalar(distance));
    }

    enterWalk() {
        if (!this.ok) return;
        this.walking = true;
        this.transform.detach();
        this.orbit.enabled = false;
        this.camera.position.set(this.orbit.target.x, 1.6, this.orbit.target.z + 3);
        this.walk.lock();
    }

    exitWalk() {
        if (!this.walking) return;
        this.walking = false;
        this.orbit.enabled = true;
        this.keys.clear();
        this.camera.position.y = Math.max(this.camera.position.y, 1.6);
        if (this.onWalkEnd) this.onWalkEnd();
    }
}

const viewer = new Viewer($("viewport-canvas"), $("viewport"));

// --------------------------------------------------------------- editing

async function commit(operations, message, source = "user") {
    if (state.busy) { toast("Still saving the previous change…"); return null; }
    state.busy = true;
    setSaveState("Saving…");
    try {
        const body = await postJSON(`${API}/revisions`, {
            base_revision_id: state.revision.id, operations, message, source,
        });
        applyRevision(body.revision);
        setSaveState(`Saved · rev ${body.revision.number}`);
        return body;
    } catch (error) {
        if (error.status === 409) {
            toast("This scene was changed elsewhere (for example in Unity). Reloaded the latest version.", "error");
            await loadProject();
        } else {
            toast(error.message, "error");
        }
        setSaveState("Not saved");
        return null;
    } finally {
        state.busy = false;
    }
}

async function moveHistory(direction) {
    try {
        const body = await postJSON(`${API}/${direction}`, { base_revision_id: state.revision.id });
        if (body.moved) applyRevision(body.revision);
        setSaveState(`Saved · rev ${body.revision.number}`);
        loadRevisions();
    } catch (error) {
        if (error.status === 409) await loadProject();
        toast(error.message, "error");
    }
}

function applyRevision(revision) {
    state.revision = revision;
    const doc = revision.scene;
    $("undo-btn").disabled = !revision.can_undo;
    $("redo-btn").disabled = !revision.can_redo;
    if (state.selectedId && !doc.objects.some((o) => o.id === state.selectedId)) state.selectedId = null;
    viewer.render(doc, state.assets);
    renderHierarchy();
    renderLights();
    renderSurfaces();
    renderProps();
    renderBadge();
    loadRevisions();
}

function objectById(id) { return state.revision.scene.objects.find((o) => o.id === id); }

/* Nearest free floor spot around the view centre, so new items do not land
 * inside existing ones. Footprints are axis-aligned approximations. */
function freeSpot(size) {
    const [cx, , cz] = viewer.ok ? viewer.floorTarget() : [0, 0, 0];
    const footprints = state.revision.scene.objects.map((o) => {
        const s = o.size || [0.5, 0.5, 0.5];
        const turned = Math.abs(Math.round(o.transform.rotation_deg[1] / 90)) % 2 === 1;
        const w = (turned ? s[2] : s[0]) * o.transform.scale[0] / 2;
        const d = (turned ? s[0] : s[2]) * o.transform.scale[2] / 2;
        return [o.transform.position[0] - w, o.transform.position[0] + w, o.transform.position[2] - d, o.transform.position[2] + d];
    });
    const hw = size[0] / 2 + 0.1;
    const hd = size[2] / 2 + 0.1;
    const free = (x, z) => footprints.every(([x0, x1, z0, z1]) => x + hw <= x0 || x - hw >= x1 || z + hd <= z0 || z - hd >= z1);
    for (let ring = 0; ring <= 20; ring++) {
        for (let i = -ring; i <= ring; i++) {
            for (const [dx, dz] of [[i, -ring], [i, ring], [-ring, i], [ring, i]]) {
                const x = round(cx + dx * 0.5);
                const z = round(cz + dz * 0.5);
                if (free(x, z)) return [x, 0, z];
            }
        }
    }
    return [cx, 0, cz];
}

function addFurniture(item) {
    commit([{ op: "add_object", catalog_id: item.catalog_id, position: freeSpot(item.size) }], `Added ${item.name}`);
}

viewer.onPick = (id) => {
    state.selectedId = id;
    renderHierarchy();
    renderProps();
    if (id) activateTab("props");
    if (viewer.ok) {
        viewer.select(id, false);
        viewer.setLocked(Boolean(id && objectById(id)?.locked));
    }
};

viewer.onTransformEnd = (node) => {
    const id = node.userData.objectId;
    commit([{
        op: "transform_object", id,
        position: node.position.toArray().map(round),
        rotation_deg: [deg(node.rotation.x), deg(node.rotation.y), deg(node.rotation.z)],
        scale: node.scale.toArray().map((v) => Math.max(0.01, round(v))),
    }], `Moved ${objectById(id)?.name || "object"}`);
};

viewer.onWalkEnd = () => { $("walk-btn").classList.remove("active"); };

// -------------------------------------------------------------- panels

function activateTab(name) {
    const button = document.querySelector(`.tab[data-tab="${name}"]`);
    if (!button) return;
    const panel = button.closest(".ws-panel");
    panel.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === button));
    panel.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.dataset.panel === name));
}

document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", () => activateTab(tab.dataset.tab)));

function renderBadge() {
    const doc = state.revision.scene;
    const badge = $("viewport-badge");
    badge.replaceChildren();
    const env = doc.environment.representation;
    const measured = Boolean(doc.space.dimensions);
    const label = env === "none" ? "No reconstruction yet · catalog preview" : `Reconstructed: ${labelOf(env)}`;
    badge.append(el("span", "pill", label));
    badge.append(el("span", `pill ${measured ? "" : "pill-warn"}`, measured ? "Measured by you" : "Unmeasured · not to scale"));
    $("environment-info").textContent = env === "none"
        ? "No reconstructed environment yet. Upload photos or a video in Capture."
        : `Environment: ${labelOf(env)} (from job ${doc.environment.source_job_id}).` +
          (env === "gaussian_splat" ? " The browser shows a point preview; full splat rendering is in the Unity app." : "");
}

function renderHierarchy() {
    const doc = state.revision.scene;
    const list = $("hierarchy");
    list.replaceChildren();
    $("object-count").textContent = doc.objects.length;
    if (!doc.objects.length) list.append(el("li", "muted small", "Empty. Add furniture or ask the AI designer."));
    for (const obj of doc.objects) {
        const item = el("li", obj.id === state.selectedId ? "selected" : "");
        item.tabIndex = 0;
        item.append(icon(obj.locked ? "fa-solid fa-lock" : "fa-solid fa-cube"), el("span", null, obj.name),
            el("span", "muted small", labelOf(obj.category)));
        item.addEventListener("click", () => viewer.onPick(obj.id));
        item.addEventListener("keydown", (e) => { if (e.key === "Enter") viewer.onPick(obj.id); });
        list.append(item);
    }
}

function renderLights() {
    const doc = state.revision.scene;
    const list = $("light-list");
    list.replaceChildren();
    for (const light of doc.lights) {
        list.append(el("li", "small", `${light.name} · ${light.type} · ${light.intensity}`));
    }
    const editor = $("lighting-editor");
    editor.replaceChildren();
    for (const light of doc.lights) {
        const row = el("div", "light-row");
        const title = el("div", "light-title");
        title.append(el("strong", null, light.name), el("span", "muted small", light.type));
        const color = el("input");
        color.type = "color";
        color.value = light.color.toLowerCase();
        const intensity = el("input");
        Object.assign(intensity, { type: "range", min: 0, max: light.type === "point" || light.type === "spot" ? 50 : 5, step: 0.1, value: light.intensity });
        const remove = el("button", "icon-btn");
        remove.title = "Remove light";
        remove.append(icon("fa-regular fa-trash-can"));
        color.addEventListener("change", () => commit([{ op: "update_light", id: light.id, color: color.value.toUpperCase() }], `Light colour: ${light.name}`));
        intensity.addEventListener("change", () => commit([{ op: "update_light", id: light.id, intensity: Number(intensity.value) }], `Light intensity: ${light.name}`));
        remove.addEventListener("click", () => commit([{ op: "remove_light", id: light.id }], `Removed ${light.name}`));
        row.append(title, color, intensity, remove);
        editor.append(row);
    }
    const dims = doc.space.dimensions;
    const form = $("dims-form");
    if (dims) { form.width.value = dims.width; form.depth.value = dims.depth; form.height.value = dims.height; }
}

function materialOptions(select, current, allowNone) {
    select.replaceChildren();
    if (allowNone) select.append(new Option("Default", ""));
    const doc = state.revision.scene;
    const ids = new Set([...Object.keys(doc.materials), ...state.catalog.materials.map((m) => m.id)]);
    for (const id of ids) {
        const def = doc.materials[id] || state.catalog.materials.find((m) => m.id === id);
        select.append(new Option(def.name, id, false, id === current));
    }
}

function renderSurfaces() {
    if (!state.catalog) return;
    const editor = $("surface-editor");
    editor.replaceChildren();
    for (const surface of ["floor", "walls", "ceiling"]) {
        const label = el("label", null, surface[0].toUpperCase() + surface.slice(1));
        const select = el("select");
        materialOptions(select, state.revision.scene.surfaces[surface].material, true);
        select.addEventListener("change", () => commit([{ op: "set_surface_material", surface, material: select.value || null }], `${surface} material`));
        label.append(select);
        editor.append(label);
    }
}

function renderProps() {
    const obj = state.selectedId && objectById(state.selectedId);
    $("props-empty").hidden = Boolean(obj);
    const form = $("props-form");
    form.hidden = !obj;
    if (!obj) return;
    const t = obj.transform;
    form.name.value = obj.name;
    ["px", "py", "pz"].forEach((k, i) => { form[k].value = t.position[i]; });
    ["rx", "ry", "rz"].forEach((k, i) => { form[k].value = t.rotation_deg[i]; });
    ["sx", "sy", "sz"].forEach((k, i) => { form[k].value = t.scale[i]; });
    form.locked.checked = Boolean(obj.locked);
    materialOptions($("props-material"), obj.material, true);
    $("props-size").textContent = obj.size
        ? `Size ${obj.size.map((v) => v.toFixed(2)).join(" × ")} m (${obj.size_source === "catalog" ? "typical catalog size, not measured" : obj.size_source || "model"})`
        : "";
}

$("props-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const obj = objectById(state.selectedId);
    if (!obj) return;
    const f = event.target;
    const num = (k) => Number(f[k].value);
    const ops = [];
    if (f.locked.checked !== Boolean(obj.locked)) ops.push({ op: "lock_object", id: obj.id, locked: f.locked.checked });
    if (!f.locked.checked) {
        if (f.name.value.trim() && f.name.value.trim() !== obj.name) ops.push({ op: "rename_object", id: obj.id, name: f.name.value });
        ops.push({ op: "transform_object", id: obj.id, position: [num("px"), num("py"), num("pz")],
                   rotation_deg: [num("rx"), num("ry"), num("rz")], scale: [num("sx"), num("sy"), num("sz")] });
        const material = f.material.value || null;
        if (material !== (obj.material || null)) ops.push({ op: "set_object_material", id: obj.id, material });
    }
    // Unlocking comes first in the batch, so later edits in it are allowed.
    if (!ops.length) return;
    commit(ops, `Edited ${obj.name}`);
});

$("props-delete").addEventListener("click", () => {
    const obj = objectById(state.selectedId);
    if (obj) commit([{ op: "remove_object", id: obj.id }], `Removed ${obj.name}`);
});

$("add-light-btn").addEventListener("click", () => {
    const target = viewer.ok ? viewer.floorTarget() : [0, 0, 0];
    commit([{ op: "add_light", type: "point", name: "Warm light", color: "#FFD9A8", intensity: 6, range: 12,
              position: [target[0], 2.5, target[2]] }], "Added light");
});

$("dims-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const f = event.target;
    commit([{ op: "set_space_dimensions", width: Number(f.width.value), depth: Number(f.depth.value),
              height: Number(f.height.value) }], "Entered measured room size");
});

function renderCatalog() {
    const list = $("furniture-list");
    const query = $("furniture-search").value.trim().toLowerCase();
    list.replaceChildren();
    $("size-note").textContent = state.catalog.size_note;
    for (const item of state.catalog.furniture) {
        if (query && !`${item.name} ${item.category}`.toLowerCase().includes(query)) continue;
        const button = el("button", "catalog-item");
        button.type = "button";
        button.append(el("strong", null, item.name),
            el("span", "muted small", `${labelOf(item.category)} · ${item.size.map((v) => v.toFixed(2)).join("×")} m`));
        button.addEventListener("click", () => addFurniture(item));
        list.append(button);
    }
    const swatches = $("material-grid");
    swatches.replaceChildren();
    for (const mat of state.catalog.materials) {
        const swatch = el("button", "swatch");
        swatch.type = "button";
        swatch.title = state.selectedId ? `Apply ${mat.name} to the selected object` : mat.name;
        const chip = el("span", "chip");
        chip.style.background = mat.color;
        swatch.append(chip, el("span", "small", mat.name));
        swatch.addEventListener("click", () => {
            if (!state.selectedId) { toast("Select an object first, or use Surfaces above."); return; }
            commit([{ op: "set_object_material", id: state.selectedId, material: mat.id }], `Material: ${mat.name}`);
        });
        swatches.append(swatch);
    }
}

$("furniture-search").addEventListener("input", renderCatalog);

// ---------------------------------------------------------- revisions

async function loadRevisions() {
    try {
        const body = await api(`${API}/revisions`);
        const list = $("timeline");
        list.replaceChildren();
        for (const rev of body.revisions) {
            const item = el("li", rev.id === body.current_revision_id ? "current" : "");
            item.append(el("span", "rev-number", `#${rev.number}`), el("span", "rev-msg", rev.message || labelOf(rev.source)),
                el("span", `pill pill-${rev.source}`, rev.source), el("span", "muted small", new Date(rev.created_at).toLocaleTimeString()));
            list.append(item);
        }
    } catch (e) { /* non-critical */ }
}

$("undo-btn").addEventListener("click", () => moveHistory("undo"));
$("redo-btn").addEventListener("click", () => moveHistory("redo"));

// -------------------------------------------------------------- capture

function uploadFiles(files, kind) {
    return new Promise((resolve) => {
        const form = new FormData();
        for (const file of files) form.append("files", file);
        const xhr = new XMLHttpRequest();
        xhr.open("POST", `${API}/upload?kind=${kind}`);
        xhr.setRequestHeader("X-CSRFToken", document.querySelector('meta[name="csrf-token"]').content);
        const progress = $("upload-progress");
        progress.hidden = false;
        xhr.upload.onprogress = (e) => {
            if (!e.lengthComputable) return;
            const pct = Math.round((e.loaded / e.total) * 100);
            $("upload-fill").style.width = `${pct}%`;
            $("upload-label").textContent = pct < 100 ? `Uploading ${pct}%` : "Checking files…";
        };
        xhr.onload = () => {
            progress.hidden = true;
            let body = {};
            try { body = JSON.parse(xhr.responseText); } catch (e) { /* ignore */ }
            const results = $("upload-results");
            results.replaceChildren();
            if (xhr.status === 413) results.append(el("li", "error", "The upload is too large."));
            for (const a of body.accepted || []) {
                results.append(el("li", "ok", `✓ ${a.original_name}${a.warnings.length ? " — " + a.warnings.join(" ") : ""}`));
            }
            for (const r of body.rejected || []) results.append(el("li", "error", `✕ ${r.file}: ${r.error}`));
            if (body.error && !body.rejected) results.append(el("li", "error", body.error));
            resolve(body);
            loadProject();
        };
        xhr.onerror = () => { progress.hidden = true; toast("Upload failed. Check your connection.", "error"); resolve({}); };
        xhr.send(form);
    });
}

$("image-input").addEventListener("change", (e) => { if (e.target.files.length) uploadFiles(e.target.files, "image"); e.target.value = ""; });
$("video-input").addEventListener("change", (e) => { if (e.target.files.length) uploadFiles(e.target.files, "video"); e.target.value = ""; });

async function reconstruct(mode) {
    try {
        await postJSON(`${API}/reconstruct`, { mode });
        toast("Reconstruction job started.");
        await loadProject();
    } catch (error) {
        toast(error.message, "error");
    }
}

$("reconstruct-image-btn").addEventListener("click", () => reconstruct("image"));
$("reconstruct-video-btn").addEventListener("click", () => reconstruct("video"));

function renderSources() {
    const grid = $("source-grid");
    grid.replaceChildren();
    const sources = [...state.assets.values()].filter((a) => a.kind === "source_image" || a.kind === "source_video");
    $("source-count").textContent = sources.length;
    for (const asset of sources) {
        const tile = el("div", "thumb");
        if (asset.kind === "source_image") {
            const img = el("img");
            img.loading = "lazy";
            img.alt = asset.original_name || "photo";
            img.src = asset.download_url;
            tile.append(img);
        } else {
            tile.append(icon("fa-solid fa-film"), el("span", "small", `${Math.round(asset.duration_seconds)} s`));
        }
        if (asset.warnings.length) { tile.classList.add("warn"); tile.title = asset.warnings.join(" "); }
        grid.append(tile);
    }
}

const ACTIVE = new Set(["queued", "preprocessing", "submitted", "processing"]);
let pollTimer = null;

function renderJobs() {
    const list = $("job-list");
    list.replaceChildren();
    if (!state.jobs.length) list.append(el("li", "muted small", "No jobs yet."));
    for (const job of state.jobs) {
        const item = el("li", `job job-${job.status}`);
        const head = el("div", "job-head");
        head.append(el("strong", null, labelOf(job.type)), el("span", `status-pill status-${job.status}`, labelOf(job.status)));
        item.append(head, el("span", "muted small", job.stage));
        if (ACTIVE.has(job.status)) {
            const bar = el("div", "bar");
            const fill = el("div", "fill");
            fill.style.width = `${job.progress}%`;
            bar.append(fill);
            const cancel = el("button", "btn btn-ghost btn-small", job.cancel_requested ? "Cancelling…" : "Cancel");
            cancel.disabled = job.cancel_requested;
            cancel.addEventListener("click", async () => {
                try { await postJSON(`/reality/api/jobs/${encodeURIComponent(job.id)}/cancel`); loadProject(); }
                catch (error) { toast(error.message, "error"); }
            });
            item.append(bar, cancel);
        }
        if (job.error_message) item.append(el("p", job.status === "blocked" ? "small notice-inline" : "small error", job.error_message));
        const coverage = job.report && job.report.coverage;
        if (coverage) {
            item.append(el("p", "small muted",
                `${coverage.distinct_sharp} usable of ${coverage.total} views (need ${coverage.minimum_required})`));
            for (const issue of coverage.issues || []) item.append(el("p", "small warn-text", issue));
        }
        list.append(item);
    }
    clearTimeout(pollTimer);
    if (state.jobs.some((j) => ACTIVE.has(j.status))) pollTimer = setTimeout(loadProject, 4000);
}

// ------------------------------------------------------------ AI designer

const EXAMPLES = [
    "Convert this room into a luxurious modern bedroom.",
    "Add a king-size bed and premium wooden furniture.",
    "Replace the flooring with polished white marble.",
    "Add warm indirect ceiling lighting.",
    "Redesign this marriage hall with crystal chandeliers.",
];

for (const text of EXAMPLES) {
    const chip = el("button", "chip-btn", text);
    chip.type = "button";
    chip.addEventListener("click", () => { $("ai-prompt").value = text; });
    $("ai-examples").append(chip);
}

function describeOp(op) {
    const name = (id) => objectById(id)?.name || id;
    switch (op.op) {
        case "add_object": return `Add ${state.catalog.furniture.find((f) => f.catalog_id === op.catalog_id)?.name || op.catalog_id}` + (op.material ? ` in ${labelOf(op.material)}` : "");
        case "remove_object": return `Remove ${name(op.id)}`;
        case "transform_object": return `Move ${name(op.id)}`;
        case "replace_object": return `Replace ${name(op.id)} with ${labelOf(op.catalog_id || op.asset_id)}`;
        case "set_object_material": return `${name(op.id)} → ${labelOf(op.material)}`;
        case "set_surface_material": return `${op.surface} → ${labelOf(op.material)}`;
        case "upsert_material": return `Define material ${op.name || op.id}`;
        case "add_light": return `Add ${op.type} light ${op.name || ""}`;
        case "update_light": return `Adjust light ${op.id}`;
        case "remove_light": return `Remove light ${op.id}`;
        default: return op.op;
    }
}

$("ai-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("ai-error").textContent = "";
    const button = $("ai-submit");
    button.disabled = true;
    button.textContent = "Designing…";
    try {
        const body = await postJSON(`${API}/redesign`, { prompt: $("ai-prompt").value });
        state.proposal = body;
        $("ai-summary").textContent = body.summary || "Proposed changes";
        const ops = $("ai-ops");
        ops.replaceChildren();
        body.operations.forEach((op) => ops.append(el("li", null, describeOp(op))));
        $("ai-proposal").hidden = false;
    } catch (error) {
        $("ai-error").textContent = error.message;
    } finally {
        button.disabled = false;
        button.replaceChildren(icon("fa-solid fa-wand-magic-sparkles"), document.createTextNode(" Propose changes"));
    }
});

$("ai-discard").addEventListener("click", () => { state.proposal = null; $("ai-proposal").hidden = true; });

$("ai-apply").addEventListener("click", async () => {
    const proposal = state.proposal;
    if (!proposal) return;
    if (proposal.base_revision_id !== state.revision.id) {
        toast("The scene changed since this proposal was made. Propose again to include the latest edits.", "error");
        return;
    }
    const result = await commit(proposal.operations, `AI: ${proposal.summary || "redesign"}`.slice(0, 300), "ai");
    if (result) { state.proposal = null; $("ai-proposal").hidden = true; }
});

// ------------------------------------------------------- export + unity

$("export-btn").addEventListener("click", async () => {
    const button = $("export-btn");
    button.disabled = true;
    try {
        const body = await postJSON(`${API}/export`);
        window.location.href = body.export.download_url;
        toast("Export ready. The download has started.");
    } catch (error) {
        toast(error.message, "error");
    } finally {
        button.disabled = false;
    }
});

$("unity-btn").addEventListener("click", async () => {
    try {
        const body = await postJSON(`${API}/client-token`);
        $("unity-api").value = body.api_base;
        $("unity-project").value = body.project_id;
        $("unity-token").value = body.token;
        $("unity-ttl").textContent = Math.round(body.expires_in / 60);
        $("unity-dialog").showModal();
    } catch (error) {
        toast(error.message, "error");
    }
});

$("unity-copy").addEventListener("click", async () => {
    const text = `server=${$("unity-api").value}\nproject=${$("unity-project").value}\ntoken=${$("unity-token").value}`;
    try { await navigator.clipboard.writeText(text); toast("Copied."); } catch (e) { toast("Copy failed; select the text manually.", "error"); }
});
$("pair-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const result = $("pair-result");
    result.className = "small";
    result.textContent = "Pairing…";
    try {
        const body = await postJSON(`${API}/pair`, { code: $("pair-code").value });
        result.textContent = `Paired${body.device_label ? " with " + body.device_label : ""}. The headset will open this project in a few seconds.`;
        result.classList.add("ok-text");
        $("pair-code").value = "";
    } catch (error) {
        result.textContent = error.message;
        result.classList.add("error");
    }
});

$("unity-close").addEventListener("click", () => {
    $("unity-token").value = "";
    $("unity-dialog").close();
});

// ------------------------------------------------------------ title

$("project-title").addEventListener("change", async (event) => {
    try {
        await api(API, { method: "PATCH", headers: { "Content-Type": "application/json" },
                         body: JSON.stringify({ title: event.target.value }) });
        document.title = `${event.target.value} • Reality Studio`;
        setSaveState("Saved");
    } catch (error) {
        toast(error.message, "error");
    }
});

// ------------------------------------------------------------ keyboard

document.querySelectorAll(".viewport-toolbar [data-mode]").forEach((button) => {
    button.addEventListener("click", () => setMode(button.dataset.mode));
});

function setMode(mode) {
    if (!viewer.ok) return;
    viewer.setMode(mode);
    document.querySelectorAll(".viewport-toolbar [data-mode]").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
}

$("frame-btn").addEventListener("click", () => viewer.ok && viewer.frame());
$("walk-btn").addEventListener("click", () => {
    if (!viewer.ok) return;
    $("walk-btn").classList.add("active");
    viewer.enterWalk();
    toast("Walk mode: WASD to move, Shift to go faster, mouse to look, Esc to exit.");
});

document.addEventListener("keydown", (event) => {
    if (viewer.walking) { viewer.keys.add(event.code); return; }
    if (event.target.closest("input, textarea, select")) return;
    const mod = event.ctrlKey || event.metaKey;
    if (mod && event.key.toLowerCase() === "z") { event.preventDefault(); moveHistory(event.shiftKey ? "redo" : "undo"); return; }
    if (mod) return;
    const key = event.key.toLowerCase();
    if (key === "w") setMode("translate");
    else if (key === "e") setMode("rotate");
    else if (key === "r") setMode("scale");
    else if (key === "f") viewer.ok && viewer.frame();
    else if ((event.key === "Delete" || event.key === "Backspace") && state.selectedId) {
        const obj = objectById(state.selectedId);
        if (obj && !obj.locked) commit([{ op: "remove_object", id: obj.id }], `Removed ${obj.name}`);
    } else if (event.key === "Escape") viewer.onPick(null);
});
document.addEventListener("keyup", (event) => viewer.keys && viewer.keys.delete(event.code));

// ------------------------------------------------------------ loading

async function loadProject() {
    try {
        const body = await api(API);
        state.project = body.project;
        state.assets = new Map(body.assets.map((a) => [a.id, a]));
        state.jobs = body.jobs;
        $("project-status").textContent = body.project.status;
        $("project-status").className = `status-pill status-${body.project.status}`;
        if (!state.revision || state.revision.id !== body.revision.id) applyRevision(body.revision);
        renderSources();
        renderJobs();
    } catch (error) {
        toast(error.message, "error");
    }
}

async function init() {
    const [catalog, status] = await Promise.all([api("/reality/api/catalog"), api("/reality/api/status")]);
    state.catalog = catalog;
    viewer.catalogModels = new Map(catalog.furniture.map((item) => [item.catalog_id, item]));
    state.limits = status.limits;
    $("image-hint").textContent = `JPEG, PNG or WebP, up to ${status.limits.max_image_mb} MB each. ` +
        `At least ${status.limits.min_images} sharp, overlapping photos taken from different positions.`;
    $("video-hint").textContent = `MP4 or MOV, ${status.limits.min_video_seconds}–${status.limits.max_video_seconds} s, ` +
        `up to ${status.limits.max_video_mb} MB. Walk slowly and keep the camera steady.`;
    if (!status.providers.length) {
        const note = el("p", "small notice-inline",
            "Reconstruction providers are pending. Captures are checked and prepared, then the job reports that no provider is configured.");
        $("capture-image").before(note);
    }
    renderCatalog();
    await loadProject();
    const start = window.location.hash.slice(1);
    if (start === "image" || start === "video") activateTab("capture");
    if (start === "design") activateTab("furniture");
    if (viewer.ok) viewer.frame();
}

init().catch((error) => toast(error.message, "error"));
