using System.Collections;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using UnityEngine.XR.Interaction.Toolkit.Locomotion.Teleportation;
using UnityEngine.XR.Management;

namespace Lionex.Reality.VR
{
    /// <summary>
    /// Switches Lionex Reality into VR when an OpenXR device is running:
    /// - replaces the desktop player with the configured XR rig at the same spot,
    /// - makes the floor a TeleportationArea,
    /// - makes unlocked furniture grabbable; on release the object is settled upright on
    ///   the floor (yaw only) and committed as one transform operation.
    /// Without an active XR loader it does nothing, so desktop builds are unaffected.
    /// </summary>
    public sealed class VrSupport : MonoBehaviour
    {
        RealityApp _app;
        GameObject _rig;
        TextMesh _panel;
        Camera _hmd;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            var host = new GameObject("Lionex Reality VR");
            DontDestroyOnLoad(host);
            host.AddComponent<VrSupport>();
        }

        IEnumerator Start()
        {
            while (RealityApp.Instance == null) yield return null;
            _app = RealityApp.Instance;

            // OpenXR may finish initialising a few frames after startup.
            var manager = XRGeneralSettings.Instance != null ? XRGeneralSettings.Instance.Manager : null;
            if (manager == null) yield break;
            var waited = 0f;
            while (manager.activeLoader == null && waited < 3f) { waited += Time.unscaledDeltaTime; yield return null; }
            if (manager.activeLoader == null) yield break; // desktop mode

            var config = Resources.Load<RealityVrConfig>("RealityVrConfig");
            if (config == null || config.XrRigPrefab == null)
            {
                Debug.LogWarning("Lionex Reality: an XR device is active but no XR rig is configured. " +
                                 "Run 'Lionex Reality ▸ Configure VR' in the Editor. Staying in desktop mode.");
                yield break;
            }

            _app.XrActive = true;
            var player = _app.Player;
            _rig = Instantiate(config.XrRigPrefab, player.transform.position, player.transform.rotation);
            _rig.name = "XR Rig (Lionex Reality)";
            player.gameObject.SetActive(false);
            _app.Selection.enabled = false;
            _app.SceneRebuilt += OnSceneRebuilt;
            if (_app.Builder != null) OnSceneRebuilt(_app.Builder);

            _hmd = _rig.GetComponentInChildren<Camera>();
            CreatePanel();
            var server = RealityServerConfig.Load();
            if (server != null && server.AutoPairInVr && !string.IsNullOrWhiteSpace(server.ServerApiBase)
                && _app.State == RealityApp.AppState.Disconnected)
                _ = _app.PairAsync(server.ServerApiBase);
        }

        /// <summary>World-space text in front of the headset: pairing code and status until the project loads.</summary>
        void CreatePanel()
        {
            var go = new GameObject("Pairing panel");
            DontDestroyOnLoad(go);
            _panel = go.AddComponent<TextMesh>();
            _panel.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            go.GetComponent<MeshRenderer>().sharedMaterial = _panel.font.material;
            _panel.fontSize = 64;
            _panel.characterSize = 0.012f;
            _panel.anchor = TextAnchor.MiddleCenter;
            _panel.alignment = TextAlignment.Center;
            _panel.color = new Color(0.96f, 0.93f, 0.86f);
        }

        void LateUpdate()
        {
            if (_panel == null || _hmd == null) return;
            var show = _app.State != RealityApp.AppState.Ready;
            _panel.gameObject.SetActive(show);
            if (!show) return;
            var head = _hmd.transform;
            var forward = Vector3.ProjectOnPlane(head.forward, Vector3.up).normalized;
            if (forward.sqrMagnitude < 0.01f) forward = Vector3.forward;
            _panel.transform.position = head.position + forward * 1.5f;
            _panel.transform.rotation = Quaternion.LookRotation(forward, Vector3.up);
            _panel.text = _app.State == RealityApp.AppState.Pairing && _app.PairingCode != null
                ? $"Lionex Reality

<size=120>{_app.PairingCode}</size>

Enter this code in Reality Studio:
your project > Open in Unity / VR"
                : $"Lionex Reality

{Wrap(_app.StatusLine, 40)}";
        }

        static string Wrap(string text, int width)
        {
            var words = (text ?? "").Split(' ');
            var lines = new System.Text.StringBuilder();
            var line = 0;
            foreach (var word in words)
            {
                if (line + word.Length > width) { lines.Append('
'); line = 0; }
                lines.Append(word).Append(' ');
                line += word.Length + 1;
            }
            return lines.ToString();
        }

        void OnSceneRebuilt(SceneBuilder builder)
        {
            if (_rig == null) return;
            if (builder.Floor != null && builder.Floor.GetComponent<TeleportationArea>() == null)
                builder.Floor.gameObject.AddComponent<TeleportationArea>();

            foreach (var handle in builder.Handles.Values)
            {
                if (handle.Data.Locked || handle.GetComponent<XRGrabInteractable>() != null) continue;
                var body = handle.gameObject.AddComponent<Rigidbody>();
                body.isKinematic = true;
                body.useGravity = false;
                var grab = handle.gameObject.AddComponent<XRGrabInteractable>();
                grab.movementType = XRBaseInteractable.MovementType.Kinematic;
                grab.throwOnDetach = false;
                grab.useDynamicAttach = true;
                var captured = handle;
                grab.selectExited.AddListener(_ => OnReleased(captured));
            }
        }

        void OnReleased(SceneObjectHandle handle)
        {
            if (handle == null) return;
            // Furniture stands on the floor: keep only the yaw, put the base back at y = 0.
            var t = handle.transform;
            t.SetPositionAndRotation(new Vector3(t.position.x, 0f, t.position.z), Quaternion.Euler(0f, t.eulerAngles.y, 0f));
            _ = _app.CommitAsync(new[] { handle.ToTransformOp() }, $"Moved {handle.Data.Name} (VR)");
        }

        void OnDestroy()
        {
            if (_app != null) _app.SceneRebuilt -= OnSceneRebuilt;
            if (_panel != null) Destroy(_panel.gameObject);
        }
    }
}
