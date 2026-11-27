using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using GLTFast;
using Lionex.Reality.Core;
using UnityEngine;

namespace Lionex.Reality
{
    /// <summary>
    /// Downloads GLB assets once per session (signed links) and instantiates them
    /// with glTFast. glTFast converts glTF's right-handed space to Unity's, so model
    /// contents need no extra conversion; only placement goes through UnityConversions.
    /// </summary>
    public sealed class ModelCache : IDisposable
    {
        public const long MaxModelBytes = 512L * 1024 * 1024;

        readonly RealityApiClient _api;
        readonly Dictionary<string, Task<GltfImport>> _imports = new Dictionary<string, Task<GltfImport>>();

        public ModelCache(RealityApiClient api) { _api = api; }

        public async Task<GameObject> InstantiateAsync(AssetInfo asset, Transform parent, CancellationToken cancellation)
        {
            if (asset.MimeType != "model/gltf-binary")
                throw new NotSupportedException($"{asset.Kind} ({asset.MimeType}) cannot be shown as a mesh.");
            if (!_imports.TryGetValue(asset.Id, out var importTask))
            {
                importTask = LoadAsync(asset, cancellation);
                _imports[asset.Id] = importTask;
            }
            GltfImport import;
            try { import = await importTask; }
            catch
            {
                _imports.Remove(asset.Id); // allow a retry after a failure
                throw;
            }
            var holder = new GameObject(asset.OriginalName ?? asset.Id);
            holder.transform.SetParent(parent, false);
            if (!await import.InstantiateMainSceneAsync(holder.transform))
            {
                UnityEngine.Object.Destroy(holder);
                throw new InvalidOperationException("The 3D model could not be instantiated.");
            }
            return holder;
        }

        async Task<GltfImport> LoadAsync(AssetInfo asset, CancellationToken cancellation)
        {
            var bytes = await _api.DownloadAsync(asset, MaxModelBytes, cancellation);
            var import = new GltfImport();
            var settings = new ImportSettings { GenerateMipMaps = true, AnisotropicFilterLevel = 4 };
            if (!await import.Load(bytes, null, settings, cancellation))
            {
                import.Dispose();
                throw new InvalidOperationException("The 3D model is not a valid GLB file.");
            }
            return import;
        }

        public void Dispose()
        {
            foreach (var task in _imports.Values)
                if (task.Status == TaskStatus.RanToCompletion) task.Result.Dispose();
            _imports.Clear();
        }
    }
}
