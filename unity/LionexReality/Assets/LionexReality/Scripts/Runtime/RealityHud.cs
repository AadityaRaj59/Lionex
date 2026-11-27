using System.Collections.Generic;
using System.Linq;
using Lionex.Reality.Core;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>
    /// Desktop UI (IMGUI: no prefabs or UI assets needed). Hidden while an XR headset is active.
    /// Panels: connect · status · furniture catalog · selected object · lighting · help.
    /// </summary>
    public sealed class RealityHud : MonoBehaviour
    {
        RealityApp _app;
        string _paste = "";
        string _server;
        Vector2 _catalogScroll, _materialScroll;
        string _catalogFilter = "";
        readonly Dictionary<string, float> _lightDraft = new Dictionary<string, float>();
        bool _showHelp;
        readonly List<Rect> _panels = new List<Rect>();
        GUIStyle _wrap;

        void Awake()
        {
            _app = GetComponent<RealityApp>();
            GetComponent<SelectionController>().PointerOverUi = PointerOverPanel;
            // Slider drafts belong to the revision they were made on.
            _app.SceneRebuilt += _ => _lightDraft.Clear();
        }

        bool PointerOverPanel()
        {
            var mouse = UnityEngine.InputSystem.Mouse.current;
            if (mouse == null) return false;
            var p = mouse.position.ReadValue();
            var gui = new Vector2(p.x, Screen.height - p.y);
            return _panels.Any(r => r.Contains(gui));
        }

        void OnGUI()
        {
            if (_app == null) return;
            _wrap ??= new GUIStyle(GUI.skin.label) { wordWrap = true };
            _panels.Clear();
            // IMGUI draws on the desktop window. In PC VR that window stays visible, so
            // connecting still happens there; editing then happens in the headset.
            if (_app.State != RealityApp.AppState.Ready) DrawConnect();
            else if (_app.XrActive) DrawVrStatus();
            else DrawEditor();
        }

        Rect Panel(Rect rect, string title)
        {
            _panels.Add(rect);
            GUI.Box(rect, title);
            return new Rect(rect.x + 10, rect.y + 24, rect.width - 20, rect.height - 34);
        }

        void DrawConnect()
        {
            var w = Mathf.Min(560, Screen.width - 40);
            var area = Panel(new Rect((Screen.width - w) / 2f, 60, w, 430), "Lionex Reality");
            GUILayout.BeginArea(area);
            if (_app.State == RealityApp.AppState.Pairing)
            {
                GUILayout.Label("Pairing code", _wrap);
                GUILayout.Label(_app.PairingCode ?? "…", new GUIStyle(GUI.skin.label) { fontSize = 40, fontStyle = FontStyle.Bold, alignment = TextAnchor.MiddleCenter }, GUILayout.Height(64));
                GUILayout.Label(_app.StatusLine, _wrap);
                if (GUILayout.Button("Cancel")) _app.CancelPairing();
                GUILayout.EndArea();
                return;
            }
            _server ??= RealityServerConfig.Load()?.ServerApiBase ?? "";
            GUILayout.Label("Pair with a code (no copying needed):", _wrap);
            GUILayout.BeginHorizontal();
            _server = GUILayout.TextField(_server);
            GUI.enabled = _app.State == RealityApp.AppState.Disconnected;
            if (GUILayout.Button("Pair", GUILayout.Width(80))) _ = _app.PairAsync(_server);
            GUI.enabled = true;
            GUILayout.EndHorizontal();
            GUILayout.Space(10);
            GUILayout.Label("In Lionex Reality Studio, open your project, choose “Open in Unity / VR”, then “Copy all”, and paste here.", _wrap);
            _paste = GUILayout.TextArea(_paste, GUILayout.Height(120));
            GUI.enabled = _app.State != RealityApp.AppState.Loading;
            if (GUILayout.Button(_app.State == RealityApp.AppState.Loading ? "Connecting…" : "Connect", GUILayout.Height(32)))
            {
                var text = _paste;
                _paste = ""; // don't keep the token in the UI
                _ = _app.ConnectAsync(text);
            }
            GUI.enabled = true;
            GUILayout.Label(_app.StatusLine, _wrap);
            GUILayout.EndArea();
        }

        void DrawEditor()
        {
            var session = _app.Session;
            var snapshot = session.Snapshot;
            var scene = session.Current.Scene;

            // Top bar
            var bar = Panel(new Rect(10, 10, Screen.width - 20, 64), null);
            GUILayout.BeginArea(bar);
            GUILayout.BeginHorizontal();
            GUILayout.Label($"<b>{snapshot.Title}</b>  ·  revision {session.Current.Number}  ·  " +
                            (scene.Dimensions != null ? "measured by you" : "unmeasured · not to scale") + "  ·  " +
                            (scene.Environment.HasReconstruction ? $"reconstruction: {scene.Environment.Representation}" : "catalog preview"),
                            new GUIStyle(GUI.skin.label) { richText = true });
            GUILayout.FlexibleSpace();
            if (GUILayout.Button("Reload", GUILayout.Width(80))) _ = session.LoadAsync();
            if (GUILayout.Button("Export GLB", GUILayout.Width(100))) _app.ExportGlb();
            if (GUILayout.Button(_showHelp ? "Hide help" : "Help", GUILayout.Width(80))) _showHelp = !_showHelp;
            if (GUILayout.Button("Disconnect", GUILayout.Width(100))) _app.Disconnect();
            GUILayout.EndHorizontal();
            GUILayout.Label(_app.StatusLine + (session.IsBusy ? "  (saving…)" : ""));
            GUILayout.EndArea();

            DrawCatalog(snapshot);
            DrawSelection(scene, snapshot);
            DrawLighting(scene);
            if (_showHelp) DrawHelp();
            DrawWarnings();
        }

        void DrawVrStatus()
        {
            var area = Panel(new Rect(10, 10, Screen.width - 20, 64), "VR session");
            GUILayout.BeginArea(area);
            GUILayout.BeginHorizontal();
            GUILayout.Label($"{_app.Session.Snapshot.Title} · revision {_app.Session.Current.Number} · {_app.StatusLine}", _wrap);
            if (GUILayout.Button("Disconnect", GUILayout.Width(100))) _app.Disconnect();
            GUILayout.EndHorizontal();
            GUILayout.EndArea();
        }

        void DrawCatalog(ProjectSnapshot snapshot)
        {
            var area = Panel(new Rect(10, 84, 250, Screen.height - 94), "Furniture");
            GUILayout.BeginArea(area);
            _catalogFilter = GUILayout.TextField(_catalogFilter);
            GUILayout.Label("Typical catalog sizes, not measurements.", _wrap);
            _catalogScroll = GUILayout.BeginScrollView(_catalogScroll);
            foreach (var item in snapshot.Furniture)
            {
                if (_catalogFilter.Length > 0 && item.Name.IndexOf(_catalogFilter, System.StringComparison.OrdinalIgnoreCase) < 0) continue;
                if (GUILayout.Button($"{item.Name}\n<size=10>{item.Size.X:0.00} × {item.Size.Y:0.00} × {item.Size.Z:0.00} m</size>",
                                     new GUIStyle(GUI.skin.button) { richText = true, alignment = TextAnchor.MiddleLeft }))
                    _app.AddCatalogItemInFront(item);
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }

        void DrawSelection(SceneDocument scene, ProjectSnapshot snapshot)
        {
            var handle = _app.Selection.Selected;
            var area = Panel(new Rect(Screen.width - 270, 84, 260, 360), handle == null ? "Selection" : handle.Data.Name);
            GUILayout.BeginArea(area);
            if (handle == null)
            {
                GUILayout.Label("Click furniture to select it. Drag to move, R / Shift+R to rotate, Delete to remove.", _wrap);
                GUILayout.EndArea();
                return;
            }
            var obj = handle.Data;
            GUILayout.Label($"{obj.Category}" + (obj.Size is Vec3 s ? $" · {s.X:0.00} × {s.Y:0.00} × {s.Z:0.00} m ({(obj.SizeSource == "catalog" ? "catalog size" : obj.SizeSource ?? "model")})" : ""), _wrap);
            GUILayout.BeginHorizontal();
            GUI.enabled = !obj.Locked;
            if (GUILayout.Button("⟲ 15°")) Rotate(handle, -15);
            if (GUILayout.Button("⟳ 15°")) Rotate(handle, 15);
            if (GUILayout.Button("Remove")) _ = _app.CommitAsync(new[] { SceneOps.Remove(obj.Id) }, $"Removed {obj.Name} (Unity)");
            GUI.enabled = true;
            GUILayout.EndHorizontal();
            if (GUILayout.Button(obj.Locked ? "Unlock" : "Lock"))
                _ = _app.CommitAsync(new[] { SceneOps.Lock(obj.Id, !obj.Locked) }, (obj.Locked ? "Unlocked " : "Locked ") + obj.Name);
            GUILayout.Label("Material");
            _materialScroll = GUILayout.BeginScrollView(_materialScroll);
            GUI.enabled = !obj.Locked;
            foreach (var material in snapshot.MaterialPresets)
            {
                var label = (material.Id == obj.Material ? "● " : "") + material.Name;
                if (GUILayout.Button(label))
                    _ = _app.CommitAsync(new[] { SceneOps.SetObjectMaterial(obj.Id, material.Id) }, $"{obj.Name}: {material.Name} (Unity)");
            }
            GUI.enabled = true;
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }

        void Rotate(SceneObjectHandle handle, float degrees)
        {
            handle.transform.Rotate(0, degrees, 0, Space.World);
            _ = _app.CommitAsync(new[] { handle.ToTransformOp() }, $"Rotated {handle.Data.Name} (Unity)");
        }

        void DrawLighting(SceneDocument scene)
        {
            var height = 40 + scene.Lights.Count * 46;
            var area = Panel(new Rect(Screen.width - 270, 454, 260, Mathf.Min(height, Screen.height - 464)), "Lighting");
            GUILayout.BeginArea(area);
            var changes = new List<JObject>();
            foreach (var light in scene.Lights)
            {
                if (!_lightDraft.TryGetValue(light.Id, out var value)) value = (float)light.Intensity;
                var max = light.Type == "point" || light.Type == "spot" ? 50f : 5f;
                GUILayout.Label($"{light.Name} ({light.Type}): {value:0.0}");
                value = GUILayout.HorizontalSlider(value, 0f, max);
                _lightDraft[light.Id] = value;
                if (Mathf.Abs(value - (float)light.Intensity) > 0.05f) changes.Add(SceneOps.UpdateLightIntensity(light.Id, value));
            }
            GUI.enabled = changes.Count > 0;
            if (GUILayout.Button("Apply lighting"))
            {
                _ = _app.CommitAsync(changes, "Lighting (Unity)");
                _lightDraft.Clear();
            }
            GUI.enabled = true;
            GUILayout.EndArea();
        }

        void DrawHelp()
        {
            var area = Panel(new Rect(Screen.width / 2f - 220, Screen.height - 190, 440, 180), "Controls");
            GUILayout.BeginArea(area);
            GUILayout.Label("Walk: W A S D (Shift = faster) · Look: hold right mouse\n" +
                            "Select: left click · Move: drag on the floor · Rotate: R / Shift+R · Remove: Delete · Deselect: Esc\n" +
                            "Every change is saved as a new revision and can be undone in Reality Studio.", _wrap);
            GUILayout.EndArea();
        }

        void DrawWarnings()
        {
            if (_app.Warnings.Count == 0) return;
            var area = Panel(new Rect(270, Screen.height - 100, Screen.width - 550, 90), "Notes");
            GUILayout.BeginArea(area);
            foreach (var warning in _app.Warnings.Take(3)) GUILayout.Label(warning, _wrap);
            GUILayout.EndArea();
        }
    }
}
