using Lionex.Reality.Core;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>Links a GameObject to its scene object id. Its transform is the object's base centre.</summary>
    [DisallowMultipleComponent]
    public sealed class SceneObjectHandle : MonoBehaviour
    {
        public string ObjectId { get; private set; }
        public SceneObject Data { get; private set; }
        public Bounds LocalBounds { get; private set; }

        public void Bind(SceneObject data, Bounds localBounds)
        {
            ObjectId = data.Id;
            Data = data;
            LocalBounds = localBounds;
        }

        /// <summary>Operation that writes this object's current Unity transform back to the scene.</summary>
        public Newtonsoft.Json.Linq.JObject ToTransformOp() => SceneOps.Transform(
            ObjectId,
            UnityConversions.ToScenePosition(transform.localPosition),
            UnityConversions.ToSceneRotation(transform.localRotation),
            UnityConversions.ToSceneScale(transform.localScale));
    }
}
