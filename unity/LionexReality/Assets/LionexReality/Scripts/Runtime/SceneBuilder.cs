using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Lionex.Reality.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lionex.Reality
{
    /// <summary>
    /// Rebuilds the Unity scene from a SceneDocument. Everything Reality creates lives
    /// under one root, so a rebuild never touches the rig, UI or other GameObjects.
    /// </summary>
    public sealed class SceneBuilder : IDisposable
    {
        public const string FloorLayerName = "RealityFloor";

        readonly MaterialFactory _materials = new MaterialFactory();
        readonly ModelCache _models;
        readonly Transform _root;
        Transform _content;
        int _generation;
        GameObject _environment;
        string _environmentKey;

        public IReadOnlyDictionary<string, SceneObjectHandle> Handles => _handles;
        readonly Dictionary<string, SceneObjectHandle> _handles = new Dictionary<string, SceneObjectHandle>();

        /// <summary>Floor collider used for walking, teleporting and placement.</summary>
        public Collider Floor { get; private set; }
        public Bounds ContentBounds { get; private set; }

        /// <summary>Raised after every rebuild (VR support subscribes to add interactables).</summary>
        public event Action<SceneBuilder> Built;
        public event Action<string> Warning;

        public SceneBuilder(ModelCache models)
        {
            _models = models;
            _root = new GameObject("Lionex Reality Scene").transform;
        }

        IReadOnlyDictionary<string, CatalogItem> _catalog = new Dictionary<string, CatalogItem>();

        public async Task BuildAsync(SceneDocument scene, IReadOnlyDictionary<string, AssetInfo> assets,
                                     IReadOnlyList<CatalogItem> furniture, CancellationToken cancellation)
        {
            var catalog = new Dictionary<string, CatalogItem>();
            foreach (var item in furniture ?? new List<CatalogItem>()) catalog[item.CatalogId] = item;
            _catalog = catalog;
            // A newer revision may arrive while models download; the older build then stops.
            var generation = ++_generation;
            if (_content != null) UnityEngine.Object.Destroy(_content.gameObject);
            _handles.Clear();
            _content = new GameObject("Content").transform;
            _content.SetParent(_root, false);

            BuildRoom(scene);
            BuildLights(scene);
            foreach (var obj in scene.Objects)
            {
                cancellation.ThrowIfCancellationRequested();
                await BuildObjectAsync(obj, scene, assets, _content, cancellation);
                if (generation != _generation) return;
            }
            await BuildEnvironmentAsync(scene, assets, cancellation);
            if (generation != _generation) return;
            ContentBounds = ComputeBounds();
            Built?.Invoke(this);
        }

        // ---------------------------------------------------------------- room

        void BuildRoom(SceneDocument scene)
        {
            var floorMat = _materials.Get(scene.ResolveMaterial(scene.SurfaceMaterials.GetValueOrDefault("floor")));
            var dims = scene.Dimensions;
            if (dims == null)
            {
                // Unmeasured: a neutral floor for orientation only. Not the user's room size.
                var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
                floor.name = "Floor (unmeasured preview)";
                floor.transform.SetParent(_content, false);
                floor.transform.localScale = new Vector3(2.4f, 1f, 2.4f); // 24 m × 24 m
                floor.GetComponent<Renderer>().sharedMaterial = floorMat;
                Floor = floor.GetComponent<Collider>();
                SetFloorLayer(floor);
                return;
            }

            var w = (float)dims.Width; var d = (float)dims.Depth; var h = (float)dims.Height;
            const float t = 0.1f; // wall thickness, placed outside the measured interior
            var room = new GameObject("Room (measured by user)").transform;
            room.SetParent(_content, false);
            var floorGo = Box("Floor", room, new Vector3(0, -t / 2, 0), new Vector3(w, t, d), floorMat);
            Floor = floorGo.GetComponent<Collider>();
            SetFloorLayer(floorGo);
            var wallMat = _materials.Get(scene.ResolveMaterial(scene.SurfaceMaterials.GetValueOrDefault("walls")));
            Box("Wall +X", room, new Vector3(w / 2 + t / 2, h / 2, 0), new Vector3(t, h, d + 2 * t), wallMat);
            Box("Wall -X", room, new Vector3(-w / 2 - t / 2, h / 2, 0), new Vector3(t, h, d + 2 * t), wallMat);
            Box("Wall +Z", room, new Vector3(0, h / 2, d / 2 + t / 2), new Vector3(w, h, t), wallMat);
            Box("Wall -Z", room, new Vector3(0, h / 2, -d / 2 - t / 2), new Vector3(w, h, t), wallMat);
            var ceilingMat = _materials.Get(scene.ResolveMaterial(scene.SurfaceMaterials.GetValueOrDefault("ceiling")));
            Box("Ceiling", room, new Vector3(0, h + t / 2, 0), new Vector3(w, t, d), ceilingMat);
        }

        static GameObject Box(string name, Transform parent, Vector3 position, Vector3 size, Material material)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go;
        }

        static void SetFloorLayer(GameObject go)
        {
            var layer = LayerMask.NameToLayer(FloorLayerName);
            if (layer >= 0) go.layer = layer;
        }

        // -------------------------------------------------------------- lights

        void BuildLights(SceneDocument scene)
        {
            var ambient = Color.black;
            foreach (var light in scene.Lights)
            {
                var color = UnityConversions.ToColor(light.Color);
                if (light.Type == "ambient")
                {
                    ambient += color * (float)light.Intensity;
                    continue;
                }
                var go = new GameObject($"Light · {light.Name}");
                go.transform.SetParent(_content, false);
                go.transform.localPosition = UnityConversions.ToUnityPosition(light.Position);
                var l = go.AddComponent<Light>();
                l.color = color;
                l.shadows = LightShadows.Soft;
                switch (light.Type)
                {
                    case "directional":
                        l.type = LightType.Directional;
                        l.intensity = (float)light.Intensity;
                        go.transform.LookAt(Vector3.zero); // three.js directional lights aim at the origin by default
                        break;
                    case "spot":
                        l.type = LightType.Spot;
                        l.intensity = (float)light.Intensity;
                        l.range = light.Range is double r && r > 0 ? (float)r : 15f;
                        l.spotAngle = light.AngleDeg is double a ? (float)a * 2f : 60f;
                        go.transform.rotation = Quaternion.LookRotation(Vector3.down);
                        break;
                    default:
                        l.type = LightType.Point;
                        l.intensity = (float)light.Intensity;
                        l.range = light.Range is double pr && pr > 0 ? (float)pr : 15f;
                        break;
                }
            }
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = ambient;
        }

        // ------------------------------------------------------------- objects

        async Task BuildObjectAsync(SceneObject obj, SceneDocument scene, IReadOnlyDictionary<string, AssetInfo> assets,
                                    Transform content, CancellationToken cancellation)
        {
            var go = new GameObject(obj.Name);
            go.transform.SetParent(content, false);
            go.transform.localPosition = UnityConversions.ToUnityPosition(obj.Position);
            go.transform.localRotation = UnityConversions.ToUnityRotation(obj.RotationDeg);
            go.transform.localScale = UnityConversions.ToUnityScale(obj.Scale);

            Bounds bounds;
            if (obj.AssetId != null && assets.TryGetValue(obj.AssetId, out var asset))
            {
                try
                {
                    var model = await _models.InstantiateAsync(asset, go.transform, cancellation);
                    bounds = LocalRendererBounds(go.transform, model);
                    AddBoxCollider(go, bounds);
                }
                catch (Exception error) when (!(error is OperationCanceledException))
                {
                    Warning?.Invoke($"Could not load the model for {obj.Name}: {error.Message}");
                    bounds = AddProxy(go, obj, scene);
                }
            }
            else if (obj.CatalogId != null && _catalog.TryGetValue(obj.CatalogId, out var item) && item.ModelUrl != null)
            {
                bounds = AddProxy(go, obj, scene); // shown until the model loads, kept if it fails
                try
                {
                    var modelAsset = new AssetInfo { Id = "catalog:" + item.CatalogId, Kind = "object_model",
                                                     MimeType = "model/gltf-binary", OriginalName = item.Name, DownloadUrl = item.ModelUrl };
                    var model = await _models.InstantiateAsync(modelAsset, go.transform, cancellation);
                    var tint = obj.Material != null && obj.Material != item.DefaultMaterial
                        ? _materials.Get(scene.ResolveMaterial(obj.Material)) : null;
                    FitModel(go.transform, model, obj.Size ?? item.Size, tint);
                    var proxy = go.transform.Find("Proxy");
                    if (proxy != null) UnityEngine.Object.Destroy(proxy.gameObject);
                }
                catch (Exception error) when (!(error is OperationCanceledException))
                {
                    Warning?.Invoke($"Could not load the model for {obj.Name}; showing a box instead. ({error.Message})");
                }
            }
            else
            {
                bounds = AddProxy(go, obj, scene);
            }

            if (content != _content) return; // superseded while loading; content is already destroyed
            var handle = go.AddComponent<SceneObjectHandle>();
            handle.Bind(obj, bounds);
            _handles[obj.Id] = handle;
        }

        /// <summary>Proportioned box at the object's catalog size (labelled as such in the UI).</summary>
        Bounds AddProxy(GameObject go, SceneObject obj, SceneDocument scene)
        {
            var size = obj.Size ?? new Vec3(0.5, 0.5, 0.5);
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = "Proxy";
            UnityEngine.Object.Destroy(box.GetComponent<Collider>());
            box.transform.SetParent(go.transform, false);
            var s = new Vector3((float)size.X, (float)size.Y, (float)size.Z);
            box.transform.localScale = s;
            box.transform.localPosition = new Vector3(0, s.y / 2f, 0); // position is the base centre
            box.GetComponent<Renderer>().sharedMaterial = _materials.Get(scene.ResolveMaterial(obj.Material));
            var bounds = new Bounds(new Vector3(0, s.y / 2f, 0), s);
            AddBoxCollider(go, bounds);
            return bounds;
        }

        /// <summary>
        /// Scale a catalog model per axis to exactly the item's size (W×H×D m) and place its base
        /// centre at the owner's origin, matching the web viewer. Optionally tint every renderer.
        /// </summary>
        static void FitModel(Transform owner, GameObject model, Vec3 size, Material tint)
        {
            var raw = LocalRendererBounds(owner, model);
            var target = new Vector3((float)size.X, (float)size.Y, (float)size.Z);
            var scale = new Vector3(target.x / Mathf.Max(raw.size.x, 1e-4f), target.y / Mathf.Max(raw.size.y, 1e-4f),
                                    target.z / Mathf.Max(raw.size.z, 1e-4f));
            model.transform.localScale = Vector3.Scale(model.transform.localScale, scale);
            var fitted = LocalRendererBounds(owner, model);
            model.transform.localPosition -= new Vector3(fitted.center.x, fitted.min.y, fitted.center.z);
            foreach (var renderer in model.GetComponentsInChildren<Renderer>())
            {
                renderer.shadowCastingMode = ShadowCastingMode.On;
                if (tint != null) renderer.sharedMaterials = Enumerable.Repeat(tint, renderer.sharedMaterials.Length).ToArray();
            }
        }

        static void AddBoxCollider(GameObject go, Bounds localBounds)
        {
            var collider = go.AddComponent<BoxCollider>();
            collider.center = localBounds.center;
            collider.size = localBounds.size;
        }

        static Bounds LocalRendererBounds(Transform owner, GameObject model)
        {
            var renderers = model.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0) return new Bounds(Vector3.up * 0.25f, Vector3.one * 0.5f);
            var inverse = owner.worldToLocalMatrix;
            var bounds = new Bounds(inverse.MultiplyPoint3x4(renderers[0].bounds.center), Vector3.zero);
            foreach (var r in renderers)
            {
                var b = r.bounds;
                for (var i = 0; i < 8; i++)
                {
                    var corner = b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                    bounds.Encapsulate(inverse.MultiplyPoint3x4(corner));
                }
            }
            return bounds;
        }

        // --------------------------------------------------------- environment

        async Task BuildEnvironmentAsync(SceneDocument scene, IReadOnlyDictionary<string, AssetInfo> assets,
                                         CancellationToken cancellation)
        {
            var env = scene.Environment;
            var key = $"{env.MeshAssetId}|{env.SplatAssetId}";
            if (key == _environmentKey) return;
            _environmentKey = key;
            if (_environment != null) UnityEngine.Object.Destroy(_environment);
            _environment = null;

            if (env.MeshAssetId != null && assets.TryGetValue(env.MeshAssetId, out var mesh))
            {
                try
                {
                    _environment = await _models.InstantiateAsync(mesh, _root, cancellation);
                    _environment.name = "Reconstructed environment (mesh)";
                    foreach (var filter in _environment.GetComponentsInChildren<MeshFilter>())
                        filter.gameObject.AddComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
                }
                catch (Exception error) when (!(error is OperationCanceledException))
                {
                    Warning?.Invoke($"Could not load the reconstructed environment: {error.Message}");
                }
            }
            else if (env.SplatAssetId != null)
            {
                // Honest gap: no Gaussian-splat renderer is bundled yet.
                Warning?.Invoke("This scene has a Gaussian-splat reconstruction. Splat rendering in Unity is pending; " +
                                "furniture and edits are still shown.");
            }
        }

        Bounds ComputeBounds()
        {
            var renderers = _root.GetComponentsInChildren<Renderer>();
            var any = false;
            var bounds = new Bounds();
            foreach (var r in renderers)
            {
                if (r.GetComponentInParent<SceneObjectHandle>() == null && r.gameObject.name.StartsWith("Floor (unmeasured")) continue;
                if (!any) { bounds = r.bounds; any = true; } else bounds.Encapsulate(r.bounds);
            }
            return any ? bounds : new Bounds(new Vector3(0, 1, 0), new Vector3(6, 2, 6));
        }

        public void Dispose()
        {
            _materials.Clear();
            if (_root != null) UnityEngine.Object.Destroy(_root.gameObject);
        }

        public Transform Root => _root;
    }
}
