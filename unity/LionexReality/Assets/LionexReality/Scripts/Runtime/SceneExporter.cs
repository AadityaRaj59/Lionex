using System;
using System.IO;
using System.Threading.Tasks;
using GLTFast.Export;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>
    /// Exports what is on screen (room, furniture, loaded models) as a GLB file in
    /// Application.persistentDataPath/Exports. For the lossless, re-importable bundle
    /// (scene.json + original assets), use Export in the web Reality Studio.
    /// </summary>
    public static class SceneExporter
    {
        public static async Task<string> ExportGlbAsync(Transform root, string projectTitle, int revisionNumber)
        {
            var folder = Path.Combine(Application.persistentDataPath, "Exports");
            Directory.CreateDirectory(folder);
            var safeTitle = string.Concat((projectTitle ?? "project").Split(Path.GetInvalidFileNameChars()));
            if (safeTitle.Length > 60) safeTitle = safeTitle.Substring(0, 60);
            var path = Path.Combine(folder, $"{safeTitle}-rev{revisionNumber}-{DateTime.Now:yyyyMMdd-HHmmss}.glb");

            var export = new GameObjectExport(new ExportSettings { Format = GltfFormat.Binary },
                                              new GameObjectExportSettings { OnlyActiveInHierarchy = true });
            export.AddScene(new[] { root.gameObject }, projectTitle ?? "Lionex Reality");
            if (!await export.SaveToFileAndDispose(path))
                throw new IOException("The GLB export failed.");
            return path;
        }
    }
}
