using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Lionex.Reality.Core;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>
    /// Entry point. Created automatically when any scene starts (see Bootstrap), or
    /// placed in the Main scene by "Lionex Reality ▸ Configure Project".
    /// Owns the session, rebuilds the scene for every server revision, and turns user
    /// actions into validated operations.
    /// </summary>
    public sealed class RealityApp : MonoBehaviour
    {
        public static RealityApp Instance { get; private set; }

        public enum AppState { Disconnected, Pairing, Loading, Ready }

        public AppState State { get; private set; } = AppState.Disconnected;
        public string StatusLine { get; private set; } = "Paste the connection details from Lionex Reality Studio.";
        public EditSession Session { get; private set; }
        public SceneBuilder Builder { get; private set; }
        public FirstPersonController Player { get; private set; }
        public SelectionController Selection { get; private set; }
        public readonly List<string> Warnings = new List<string>();

        /// <summary>Code to show while pairing (e.g. "K7QF-9MZD"), otherwise null.</summary>
        public string PairingCode { get; private set; }

        /// <summary>True while an XR device drives the camera (set by the VR assembly).</summary>
        public bool XrActive { get; set; }

        /// <summary>Raised after each rebuild; the VR module hooks interactables here.</summary>
        public event Action<SceneBuilder> SceneRebuilt;

        RealityApiClient _api;
        ModelCache _models;
        CancellationTokenSource _lifetime = new CancellationTokenSource();
        bool _rebuildQueued;
        bool _firstBuild = true;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Bootstrap()
        {
            if (Instance != null || FindAnyObjectByType<RealityApp>() != null) return;
            new GameObject("Lionex Reality").AddComponent<RealityApp>();
        }

        void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            Application.targetFrameRate = -1;

            var player = new GameObject("Player");
            player.AddComponent<CharacterController>();
            Player = player.AddComponent<FirstPersonController>();
            foreach (var cam in FindObjectsByType<Camera>(FindObjectsSortMode.None))
                if (cam != Player.Eye) cam.gameObject.SetActive(false); // avoid two active cameras
            Selection = gameObject.AddComponent<SelectionController>();
            Selection.Eye = Player.Eye;
            Selection.TransformFinished += (handle, message) => _ = CommitAsync(new[] { handle.ToTransformOp() }, message);
            Selection.DeleteRequested += handle => _ = CommitAsync(new[] { SceneOps.Remove(handle.ObjectId) }, $"Removed {handle.Data.Name} (Unity)");
            gameObject.AddComponent<RealityHud>();
        }

        public async Task ConnectAsync(string pastedText)
        {
            if (State == AppState.Loading || State == AppState.Pairing) return;
            ConnectionInfo connection;
            try { connection = ConnectionInfo.Parse(pastedText); }
            catch (FormatException error) { SetStatus(error.Message); return; }
            await ConnectAsync(connection);
        }

        /// <summary>
        /// Headset pairing: shows a short code, waits until the user enters it in
        /// Reality Studio, then connects with the issued project token.
        /// </summary>
        public async Task PairAsync(string serverApiBase)
        {
            if (State != AppState.Disconnected) return;
            PairingClient pairing;
            try { pairing = new PairingClient(serverApiBase, new UnityHttpTransport()); }
            catch (FormatException error) { SetStatus(error.Message); return; }

            State = AppState.Pairing;
            try
            {
                var ticket = await pairing.StartAsync(SystemInfo.deviceModel, _lifetime.Token);
                PairingCode = ticket.Code;
                SetStatus($"In Lionex Reality Studio, open your project ▸ Open in Unity / VR ▸ enter {ticket.Code}");
                var connection = await pairing.WaitForConfirmationAsync(ticket, _lifetime.Token);
                PairingCode = null;
                State = AppState.Disconnected;
                await ConnectAsync(connection);
            }
            catch (OperationCanceledException)
            {
                PairingCode = null;
                State = AppState.Disconnected;
            }
            catch (RealityApiException error)
            {
                PairingCode = null;
                State = AppState.Disconnected;
                SetStatus(error.Message);
            }
        }

        public void CancelPairing()
        {
            if (State != AppState.Pairing) return;
            _lifetime.Cancel();
            _lifetime.Dispose();
            _lifetime = new CancellationTokenSource();
            PairingCode = null;
            State = AppState.Disconnected;
            SetStatus("Pairing cancelled.");
        }

        async Task ConnectAsync(ConnectionInfo connection)
        {
            if (State == AppState.Loading) return;
            DisposeSession();
            State = AppState.Loading;
            SetStatus($"Connecting to {connection}…");
            _api = new RealityApiClient(connection, new UnityHttpTransport());
            _models = new ModelCache(_api);
            Builder = new SceneBuilder(_models);
            Builder.Warning += AddWarning;
            Selection.Builder = Builder;
            Session = new EditSession(_api);
            Session.Status += SetStatus;
            Session.RevisionChanged += _ => QueueRebuild();
            try
            {
                await Session.LoadAsync(_lifetime.Token);
                State = AppState.Ready;
            }
            catch (RealityApiException error)
            {
                State = AppState.Disconnected;
                SetStatus(error.Message);
                DisposeSession();
            }
        }

        void QueueRebuild()
        {
            if (_rebuildQueued) return;
            _rebuildQueued = true;
            _ = RebuildAsync();
        }

        async Task RebuildAsync()
        {
            await Task.Yield(); // coalesce several revision events in one frame
            _rebuildQueued = false;
            var selectedId = Selection.Selected != null ? Selection.Selected.ObjectId : null;
            try
            {
                Warnings.Clear();
                var snapshot = Session.Snapshot;
                await Builder.BuildAsync(snapshot.Revision.Scene, snapshot.Assets, snapshot.Furniture, _lifetime.Token);
                Selection.Reselect(selectedId);
                if (_firstBuild)
                {
                    _firstBuild = false;
                    PlacePlayerAtEntrance();
                }
                SceneRebuilt?.Invoke(Builder);
            }
            catch (OperationCanceledException) { }
            catch (Exception error)
            {
                Debug.LogException(error);
                SetStatus("The scene could not be displayed: " + error.Message);
            }
        }

        void PlacePlayerAtEntrance()
        {
            var bounds = Builder.ContentBounds;
            var dims = Session.Current.Scene.Dimensions;
            // Stand inside the room near one wall, or in front of the furniture when unmeasured.
            var z = dims != null ? -(float)dims.Depth / 2f + 0.6f : bounds.min.z - 2.5f;
            Player.Teleport(new Vector3(bounds.center.x, 0.05f, z), 0f);
        }

        public async Task<CommitResult> CommitAsync(IReadOnlyList<JObject> operations, string message)
        {
            if (Session == null) return new CommitResult(CommitOutcome.Failed, "Not connected.");
            var result = await Session.CommitAsync(operations, message, _lifetime.Token);
            if (result.Outcome == CommitOutcome.Busy) SetStatus(result.Message);
            return result;
        }

        public void AddCatalogItemInFront(CatalogItem item)
        {
            var eye = Player.Eye.transform;
            var forward = Vector3.ProjectOnPlane(eye.forward, Vector3.up).normalized;
            if (forward.sqrMagnitude < 0.01f) forward = Vector3.forward;
            var distance = 1.2f + (float)Math.Max(item.Size.X, item.Size.Z) / 2f;
            var unityPos = Player.transform.position + forward * distance;
            unityPos.y = 0;
            // Face the user: rotate the item's front (+Z in scene space) toward the player.
            var yaw = Quaternion.LookRotation(-forward, Vector3.up);
            _ = CommitAsync(new[] { SceneOps.AddCatalogObject(item.CatalogId,
                    UnityConversions.ToScenePosition(unityPos), UnityConversions.ToSceneRotation(yaw)) },
                $"Added {item.Name} (Unity)");
        }

        public async void ExportGlb()
        {
            if (Builder == null) return;
            try
            {
                var path = await SceneExporter.ExportGlbAsync(Builder.Root, Session.Snapshot.Title, Session.Current.Number);
                SetStatus("Exported " + path);
            }
            catch (Exception error)
            {
                SetStatus("Export failed: " + error.Message);
            }
        }

        public void Disconnect()
        {
            DisposeSession();
            State = AppState.Disconnected;
            SetStatus("Disconnected. The access key was discarded.");
        }

        void SetStatus(string message) { StatusLine = message; }
        void AddWarning(string warning) { if (!Warnings.Contains(warning)) Warnings.Add(warning); }

        void DisposeSession()
        {
            _lifetime.Cancel();
            _lifetime.Dispose();
            _lifetime = new CancellationTokenSource();
            if (Selection != null) Selection.Select(null);
            Builder?.Dispose();
            _models?.Dispose();
            Builder = null;
            _models = null;
            _api = null; // drops the only reference to the token
            Session = null;
            _firstBuild = true;
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
            DisposeSession();
        }
    }
}
