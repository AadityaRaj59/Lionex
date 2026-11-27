using UnityEngine;

namespace Lionex.Reality.VR
{
    /// <summary>
    /// Points at the XR rig prefab to use in VR. Created at Resources/RealityVrConfig by
    /// "Lionex Reality ▸ Configure VR" from the XR Interaction Toolkit "Starter Assets" sample.
    /// </summary>
    [CreateAssetMenu(menuName = "Lionex Reality/VR Config")]
    public sealed class RealityVrConfig : ScriptableObject
    {
        [Tooltip("XR Origin rig with controllers, ray/teleport interactors and locomotion (XRI Starter Assets 'XR Origin (XR Rig)').")]
        public GameObject XrRigPrefab;
    }
}
