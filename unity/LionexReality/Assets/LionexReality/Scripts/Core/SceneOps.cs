using Newtonsoft.Json.Linq;

namespace Lionex.Reality.Core
{
    /// <summary>
    /// Builders for the server's scene operations (docs/REALITY_API.md).
    /// All vectors are in scene (three.js) space; convert from Unity with
    /// <see cref="CoordinateConversion"/> first. The server validates everything.
    /// </summary>
    public static class SceneOps
    {
        static JArray V(Vec3 v) => new JArray(CoordinateConversion.Clean(v.X), CoordinateConversion.Clean(v.Y), CoordinateConversion.Clean(v.Z));

        public static JObject AddCatalogObject(string catalogId, Vec3 position, Vec3 rotationDeg) => new JObject
        {
            ["op"] = "add_object", ["catalog_id"] = catalogId, ["position"] = V(position), ["rotation_deg"] = V(rotationDeg),
        };

        public static JObject AddAssetObject(string assetId, Vec3 position) => new JObject
        {
            ["op"] = "add_object", ["asset_id"] = assetId, ["position"] = V(position),
        };

        public static JObject Remove(string objectId) => new JObject { ["op"] = "remove_object", ["id"] = objectId };

        public static JObject Transform(string objectId, Vec3 position, Vec3 rotationDeg, Vec3 scale) => new JObject
        {
            ["op"] = "transform_object", ["id"] = objectId,
            ["position"] = V(position), ["rotation_deg"] = V(rotationDeg), ["scale"] = V(scale),
        };

        public static JObject SetObjectMaterial(string objectId, string materialId) => new JObject
        {
            ["op"] = "set_object_material", ["id"] = objectId, ["material"] = materialId,
        };

        public static JObject SetSurfaceMaterial(string surface, string materialId) => new JObject
        {
            ["op"] = "set_surface_material", ["surface"] = surface, ["material"] = materialId,
        };

        public static JObject UpdateLightIntensity(string lightId, double intensity) => new JObject
        {
            ["op"] = "update_light", ["id"] = lightId, ["intensity"] = CoordinateConversion.Clean(intensity),
        };

        public static JObject Lock(string objectId, bool locked) => new JObject
        {
            ["op"] = "lock_object", ["id"] = objectId, ["locked"] = locked,
        };
    }
}
