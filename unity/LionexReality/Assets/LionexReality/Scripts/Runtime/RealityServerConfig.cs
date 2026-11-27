using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>
    /// Build-time server address used for headset pairing (no secrets in here).
    /// Create at Assets/LionexReality/Resources/RealityServerConfig via
    /// Create ▸ Lionex Reality ▸ Server Config, and set e.g. https://lionex.example/reality/api/client.
    /// </summary>
    [CreateAssetMenu(menuName = "Lionex Reality/Server Config")]
    public sealed class RealityServerConfig : ScriptableObject
    {
        [Tooltip("Reality client API base, e.g. https://your-domain/reality/api/client")]
        public string ServerApiBase = "";

        [Tooltip("Start pairing automatically when the app opens in a headset.")]
        public bool AutoPairInVr = true;

        public static RealityServerConfig Load() => Resources.Load<RealityServerConfig>("RealityServerConfig");
    }
}
