# Lionex Reality — Unity application

**Status: the engine-free core is compiled and tested, including against the live server. The Unity-specific layers (Runtime, VR, Editor) have NOT been compiled or run.** The Unity Editor is not installed on the machine used so far. Everything Unity-specific below must be verified in the Editor before it counts as done.

## Layout (`unity/LionexReality/`)

```
Packages/manifest.json             URP, Input System, XRI 3, OpenXR, XR Management, glTFast, Newtonsoft, Test Framework
Assets/LionexReality/Scripts/
  Core/      Lionex.Reality.Core    no UnityEngine reference (noEngineReferences: true)
    PairingClient.cs                headset pairing: start → show code → poll → ConnectionInfo (no token ever typed)
    ConnectionInfo.cs               parses "Copy all" text; HTTPS only (HTTP allowed for localhost); token kept in memory only
    CoordinateConversion.cs         three.js (right-handed) ⇄ Unity (left-handed): mirror Z; quaternion (-x,-y,z,w)
    SceneDocument.cs                typed, read-only view of scene JSON v1; refuses newer versions
    SceneOps.cs                     builders for the server's validated operations
    RealityApiClient.cs             Bearer API; GET retries with backoff; commits never retried; 409 → RevisionConflictException
    EditSession.cs                  one commit at a time against the shown revision; reloads on conflict, never re-applies blindly
  Runtime/   Lionex.Reality.Runtime
    RealityApp.cs                   bootstrap (RuntimeInitializeOnLoad), connect, rebuild per revision, place player, commit edits
    SceneBuilder.cs                 room (only if the user measured it), catalog proxies, GLB models, lights, reconstructed mesh
    ModelCache.cs                   GLB download through signed links (512 MB cap) + glTFast instantiation
    MaterialFactory.cs              URP Lit materials from scene materials (template in Resources survives build stripping)
    FirstPersonController.cs        WASD + right-mouse look, 1.6 m eye height, gravity
    SelectionController.cs          click to select, drag on floor, R/Shift+R rotate 15°, Delete; one commit per gesture
    RealityHud.cs                   IMGUI: connect, status, furniture catalog, material, lock, lighting, export, help
    SceneExporter.cs                GLB export of what is on screen (glTFast export)
    UnityHttpTransport.cs           UnityWebRequest, redirects disabled
  VR/        Lionex.Reality.VR      separate assembly, so desktop still compiles if XR APIs differ
    VrSupport.cs                    when an OpenXR loader is active: swap in the XR rig, floor becomes a TeleportationArea,
                                    unlocked furniture becomes XRGrabInteractable; on release it is set upright on the floor and committed
    RealityVrConfig.cs              Resources asset pointing at the XR rig prefab
  Editor/    ProjectSetup.cs        menus: "Lionex Reality ▸ Configure Project" and "Lionex Reality ▸ Configure VR"
Assets/LionexReality/Tests/EditMode/ CoreTests.cs (23 test cases) + real_revision.json (a real server revision)
DotNetTests/                        compiles Core + tests with plain `dotnet test` (C# 9, warnings as errors);
                                    LiveServerTests.cs runs the core against a real Lionex server when REALITY_LIVE_CONNECTION is set
```

## First open (Unity 6 LTS)

1. Unity Hub ▸ **Add project from disk** ▸ `unity/LionexReality`. Open it with a **Unity 6 LTS** editor.
2. If Package Manager reports a version it can't resolve in `Packages/manifest.json`, accept the version it offers. The pinned versions are my best knowledge and **have not been resolved against a real registry**.
3. Run **Lionex Reality ▸ Configure Project**. It creates the URP asset and renderer, the `RealityLit`/`RealityUnlit` template materials, the `RealityFloor` layer, the `Main` scene, build settings and linear colour space.
4. **Window ▸ General ▸ Test Runner ▸ EditMode ▸ Run All** should pass all 23 core test cases.
5. Press Play. In the web Reality Studio, open a project, click **Open in Unity / VR → Copy all**, paste it into the panel and click **Connect**.
6. Commit the generated `.meta` files and settings that Unity creates.

## VR (OpenXR)

1. Package Manager ▸ XR Interaction Toolkit ▸ Samples ▸ import **Starter Assets**.
2. Run **Lionex Reality ▸ Configure VR** (links the `XR Origin (XR Rig)` prefab).
3. Project Settings ▸ XR Plug-in Management: enable **OpenXR** for your target, and add your headset's interaction profile (for example Oculus Touch or Valve Index).
4. **PC VR:** run with a headset connected. You connect on the desktop window, then move furniture in the headset with grab and teleport.
5. **Standalone headset (e.g. Quest):** create `Assets/LionexReality/Resources/RealityServerConfig` (Create ▸ Lionex Reality ▸ Server Config) with your server's `https://…/reality/api/client`. In the headset the app starts pairing automatically and shows an 8-character code in front of you. Enter it in Reality Studio ▸ Open in Unity / VR ▸ **Pair headset**. Android/Quest build settings (target, OpenXR Meta features) still have to be set and tested on a device.

## Verification done (2026-11-27, .NET SDK 8.0.428, C# 9, warnings as errors)

- **Core compiles** and **23/23 unit tests pass** (`dotnet test unity/LionexReality/DotNetTests`).
- **Mutation check:** dropping the Z-mirror from the rotation conversion makes exactly the two rotation tests fail, so the tests do detect a wrong conversion.
- **Live server: 6/6 pass** (including headset pairing end to end) against the real Flask server and PostgreSQL. They cover loading the project and catalog; add, then a Unity-space move and rotate, then remove, with every pose coming back exactly; a stale edit from a second session getting 409 and reloading with no overwrite; an invalid operation rejected with the view kept; and a forged token refused with 401; pairing start, confirm through the CSRF-protected browser endpoint, then the headset loading the project with its new token.
- Compiling the pairing code caught a real type error (`int` vs `long` status) that Unity would also have failed on; fixed. The server recorded these as revisions with `source = unity`.
- Rotation conversion was also checked independently in Python: 2,000 random rotations and points, max error 1.3e-15. Scene yaw +90° becomes Unity −90°.
- `real_revision.json` is real server output (the bedroom edited in the browser test).

Run the live tests yourself (only against a disposable project, never production):

```powershell
$env:REALITY_LIVE_CONNECTION = "server=http://127.0.0.1:5000/reality/api/client`nproject=prj_…`ntoken=…"
dotnet test unity/LionexReality/DotNetTests
```

## Not verified (must happen in the Editor before this phase is called done)

- Compilation of the Runtime, VR and Editor assemblies (they need UnityEngine, glTFast and XRI)
- Package versions in the manifest
- glTFast import/export APIs (`GltfImport.Load(byte[] …)`, `GameObjectExport`) against the installed glTFast version
- XRI 3 component setup (`XRGrabInteractable`, `TeleportationArea`) with the Starter Assets rig
- Any run on real hardware, OpenXR or otherwise; performance

## Known gaps

- Gaussian splats: no splat renderer is bundled, so the app shows a note instead. A licensed third-party renderer needs choosing.
- No undo/redo inside Unity (it's in the web studio; every Unity edit is a normal revision).
- IMGUI is functional, not branded. A world-space VR menu (catalog in the headset) is not built.
- Splats, LOD and texture compression for large reconstructions aren't handled yet. Only catalog proxies and glTFast's own import are used.
