using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace Lionex.Reality.Core
{
    /// <summary>
    /// Read-only typed view over the server's scene JSON (schema lionex.reality.scene v1).
    /// The client never edits this document directly: changes are sent as operations
    /// (see <see cref="SceneOps"/>) and the server returns the new revision.
    /// </summary>
    public sealed class SceneDocument
    {
        public const string Schema = "lionex.reality.scene";
        public const int SupportedVersion = 1;

        public JObject Raw { get; }
        public string SpaceType { get; }
        public RoomDimensions Dimensions { get; }
        public EnvironmentInfo Environment { get; }
        public IReadOnlyDictionary<string, MaterialDef> Materials { get; }
        public IReadOnlyDictionary<string, string> SurfaceMaterials { get; }
        public IReadOnlyList<SceneObject> Objects { get; }
        public IReadOnlyList<SceneLight> Lights { get; }

        public SceneDocument(JObject raw)
        {
            Raw = raw ?? throw new ArgumentNullException(nameof(raw));
            if ((string)raw["schema"] != Schema)
                throw new FormatException("Not a Lionex Reality scene.");
            var version = (int?)raw["version"] ?? 0;
            if (version > SupportedVersion)
                throw new FormatException($"Scene version {version} is newer than this app supports ({SupportedVersion}). Update Lionex Reality.");

            var space = raw["space"] as JObject ?? new JObject();
            SpaceType = (string)space["type"] ?? "other";
            Dimensions = space["dimensions"] is JObject d ? new RoomDimensions(
                (double)d["width"], (double)d["depth"], (double)d["height"], (string)d["source"] ?? "user") : null;

            var env = raw["environment"] as JObject ?? new JObject();
            Environment = new EnvironmentInfo(
                (string)env["representation"] ?? "none",
                (string)env["mesh_asset_id"], (string)env["splat_asset_id"], (string)env["source_job_id"]);

            Materials = (raw["materials"] as JObject ?? new JObject()).Properties()
                .ToDictionary(p => p.Name, p => MaterialDef.From(p.Name, (JObject)p.Value));

            SurfaceMaterials = (raw["surfaces"] as JObject ?? new JObject()).Properties()
                .ToDictionary(p => p.Name, p => (string)p.Value["material"]);

            Objects = (raw["objects"] as JArray ?? new JArray()).OfType<JObject>().Select(SceneObject.From).ToList();
            Lights = (raw["lights"] as JArray ?? new JArray()).OfType<JObject>().Select(SceneLight.From).ToList();
        }

        public SceneObject FindObject(string id) => Objects.FirstOrDefault(o => o.Id == id);

        public MaterialDef ResolveMaterial(string id) =>
            id != null && Materials.TryGetValue(id, out var m) ? m : null;

        internal static Vec3 ReadVec3(JToken token, Vec3 fallback)
        {
            if (!(token is JArray a) || a.Count != 3) return fallback;
            return new Vec3((double)a[0], (double)a[1], (double)a[2]);
        }
    }

    public sealed class RoomDimensions
    {
        public double Width { get; }
        public double Depth { get; }
        public double Height { get; }
        /// <summary>Always "user" today: Lionex never invents measurements.</summary>
        public string Source { get; }
        public RoomDimensions(double w, double d, double h, string source) { Width = w; Depth = d; Height = h; Source = source; }
    }

    public sealed class EnvironmentInfo
    {
        public string Representation { get; }
        public string MeshAssetId { get; }
        public string SplatAssetId { get; }
        public string SourceJobId { get; }
        public bool HasReconstruction => Representation != "none";
        public EnvironmentInfo(string rep, string mesh, string splat, string job)
        { Representation = rep; MeshAssetId = mesh; SplatAssetId = splat; SourceJobId = job; }
    }

    public sealed class MaterialDef
    {
        public string Id { get; private set; }
        public string Name { get; private set; }
        /// <summary>sRGB colour as 0–1 components.</summary>
        public double R { get; private set; }
        public double G { get; private set; }
        public double B { get; private set; }
        public double Roughness { get; private set; }
        public double Metalness { get; private set; }
        public bool IsTransparent => Id != null && (Id.Contains("glass") || Id.Contains("crystal"));

        public static MaterialDef From(string id, JObject o)
        {
            var hex = ((string)o["color"] ?? "#CCCCCC").TrimStart('#');
            if (hex.Length != 6) hex = "CCCCCC";
            return new MaterialDef
            {
                Id = id,
                Name = (string)o["name"] ?? id,
                R = Convert.ToInt32(hex.Substring(0, 2), 16) / 255.0,
                G = Convert.ToInt32(hex.Substring(2, 2), 16) / 255.0,
                B = Convert.ToInt32(hex.Substring(4, 2), 16) / 255.0,
                Roughness = (double?)o["roughness"] ?? 0.6,
                Metalness = (double?)o["metalness"] ?? 0.0,
            };
        }
    }

    public sealed class SceneObject
    {
        public string Id { get; private set; }
        public string Name { get; private set; }
        public string Category { get; private set; }
        public string CatalogId { get; private set; }
        public string AssetId { get; private set; }
        /// <summary>Base-centre position in scene (three.js) space.</summary>
        public Vec3 Position { get; private set; }
        public Vec3 RotationDeg { get; private set; }
        public Vec3 Scale { get; private set; }
        /// <summary>Width × height × depth in metres, or null for model assets without size.</summary>
        public Vec3? Size { get; private set; }
        public string SizeSource { get; private set; }
        public string Material { get; private set; }
        public bool Locked { get; private set; }

        public static SceneObject From(JObject o)
        {
            var t = o["transform"] as JObject ?? new JObject();
            return new SceneObject
            {
                Id = (string)o["id"],
                Name = (string)o["name"] ?? "Object",
                Category = (string)o["category"] ?? "object",
                CatalogId = (string)o["catalog_id"],
                AssetId = (string)o["asset_id"],
                Position = SceneDocument.ReadVec3(t["position"], Vec3.Zero),
                RotationDeg = SceneDocument.ReadVec3(t["rotation_deg"], Vec3.Zero),
                Scale = SceneDocument.ReadVec3(t["scale"], Vec3.One),
                Size = o["size"] is JArray ? SceneDocument.ReadVec3(o["size"], Vec3.One) : (Vec3?)null,
                SizeSource = (string)o["size_source"],
                Material = (string)o["material"],
                Locked = (bool?)o["locked"] ?? false,
            };
        }
    }

    public sealed class SceneLight
    {
        public string Id { get; private set; }
        public string Name { get; private set; }
        public string Type { get; private set; }
        public MaterialDef Color { get; private set; }
        public double Intensity { get; private set; }
        public Vec3 Position { get; private set; }
        public double? Range { get; private set; }
        public double? AngleDeg { get; private set; }

        public static SceneLight From(JObject o) => new SceneLight
        {
            Id = (string)o["id"],
            Name = (string)o["name"] ?? "Light",
            Type = (string)o["type"] ?? "point",
            Color = MaterialDef.From("light", new JObject { ["color"] = o["color"] ?? "#FFFFFF" }),
            Intensity = (double?)o["intensity"] ?? 1.0,
            Position = SceneDocument.ReadVec3(o["position"], Vec3.Zero),
            Range = (double?)o["range"],
            AngleDeg = (double?)o["angle_deg"],
        };
    }
}
