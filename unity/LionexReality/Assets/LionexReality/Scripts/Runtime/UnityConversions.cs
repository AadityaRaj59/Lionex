using Lionex.Reality.Core;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>Bridges engine-free scene types to Unity types (applies the Z-mirror).</summary>
    public static class UnityConversions
    {
        public static Vector3 ToUnityPosition(Vec3 scenePosition)
        {
            var p = CoordinateConversion.PositionToUnity(scenePosition);
            return new Vector3((float)p.X, (float)p.Y, (float)p.Z);
        }

        public static Vec3 ToScenePosition(Vector3 unityPosition) =>
            CoordinateConversion.PositionFromUnity(new Vec3(unityPosition.x, unityPosition.y, unityPosition.z));

        public static Quaternion ToUnityRotation(Vec3 sceneEulerDeg)
        {
            var q = CoordinateConversion.RotationToUnity(sceneEulerDeg);
            return new Quaternion((float)q.X, (float)q.Y, (float)q.Z, (float)q.W);
        }

        public static Vec3 ToSceneRotation(Quaternion unityRotation) =>
            CoordinateConversion.RotationFromUnity(new Quat(unityRotation.x, unityRotation.y, unityRotation.z, unityRotation.w));

        public static Vector3 ToUnityScale(Vec3 s) => new Vector3((float)s.X, (float)s.Y, (float)s.Z);
        public static Vec3 ToSceneScale(Vector3 s) => new Vec3(s.x, s.y, s.z);

        public static Color ToColor(MaterialDef m, float alpha = 1f) => new Color((float)m.R, (float)m.G, (float)m.B, alpha);
    }
}
