using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace Lionex.Reality.Core
{
    public sealed class HttpRequestSpec
    {
        public string Method = "GET";
        public string Url;
        public Dictionary<string, string> Headers = new Dictionary<string, string>();
        public byte[] Body;
        public int TimeoutSeconds = 30;
    }

    public sealed class HttpResponseData
    {
        public long Status;
        public byte[] Body;
        public string NetworkError; // non-null when no HTTP response was received
        public string Text => Body == null ? "" : Encoding.UTF8.GetString(Body);
    }

    /// <summary>Abstracts the HTTP stack: UnityWebRequest in the app, a fake in tests.</summary>
    public interface IHttpTransport
    {
        Task<HttpResponseData> SendAsync(HttpRequestSpec request, CancellationToken cancellation);
    }

    public class RealityApiException : Exception
    {
        public long Status { get; }
        public string Code { get; }
        public RealityApiException(long status, string code, string message) : base(message) { Status = status; Code = code; }
    }

    /// <summary>Thrown when the scene changed on the server since it was loaded (HTTP 409).</summary>
    public sealed class RevisionConflictException : RealityApiException
    {
        public long CurrentRevisionId { get; }
        public RevisionConflictException(long current, string message) : base(409, "revision_conflict", message) { CurrentRevisionId = current; }
    }

    public sealed class AssetInfo
    {
        public string Id { get; set; }
        public string Kind { get; set; }
        public string MimeType { get; set; }
        public string OriginalName { get; set; }
        public long Bytes { get; set; }
        public string DownloadUrl { get; set; }
    }

    public sealed class Revision
    {
        public long Id { get; set; }
        public int Number { get; set; }
        public string Source { get; set; }
        public string Message { get; set; }
        public SceneDocument Scene { get; set; }
    }

    public sealed class CatalogItem
    {
        public string CatalogId { get; set; }
        public string Name { get; set; }
        public string Category { get; set; }
        public Vec3 Size { get; set; }
        /// <summary>Default material id; when an object keeps it, the model's own colours are shown.</summary>
        public string DefaultMaterial { get; set; }
        /// <summary>Public GLB model for this item (server-relative), or null for a proxy box.</summary>
        public string ModelUrl { get; set; }
    }

    public sealed class ProjectSnapshot
    {
        public string ProjectId { get; set; }
        public string Title { get; set; }
        public string SpaceType { get; set; }
        public Revision Revision { get; set; }
        public IReadOnlyDictionary<string, AssetInfo> Assets { get; set; }
        public IReadOnlyList<CatalogItem> Furniture { get; set; }
        public IReadOnlyList<MaterialDef> MaterialPresets { get; set; }
    }

    /// <summary>
    /// Client for the Reality Unity API (Bearer token, see docs/REALITY_API.md).
    /// Network errors and 5xx on GET are retried with backoff; commits are never
    /// retried automatically (the server would reject a duplicate as a conflict anyway).
    /// </summary>
    public sealed class RealityApiClient
    {
        readonly IHttpTransport _http;
        public ConnectionInfo Connection { get; }
        public int MaxGetAttempts { get; set; } = 3;
        public Func<int, Task> Delay { get; set; } = attempt => Task.Delay(500 * (1 << attempt));

        public RealityApiClient(ConnectionInfo connection, IHttpTransport http)
        {
            Connection = connection ?? throw new ArgumentNullException(nameof(connection));
            _http = http ?? throw new ArgumentNullException(nameof(http));
        }

        HttpRequestSpec Request(string method, string path, JObject body = null)
        {
            var spec = new HttpRequestSpec { Method = method, Url = Connection.ApiBase + path };
            spec.Headers["Authorization"] = "Bearer " + Connection.Token;
            spec.Headers["Accept"] = "application/json";
            if (body != null)
            {
                spec.Headers["Content-Type"] = "application/json";
                spec.Body = Encoding.UTF8.GetBytes(body.ToString(Formatting.None));
            }
            return spec;
        }

        public async Task<ProjectSnapshot> GetProjectAsync(CancellationToken cancellation = default)
        {
            var json = await SendJsonAsync(Request("GET", "/project"), retry: true, cancellation);
            return ParseSnapshot(json);
        }

        /// <summary>Commit operations on top of <paramref name="baseRevisionId"/>; returns the new revision.</summary>
        public async Task<Revision> CommitAsync(long baseRevisionId, IEnumerable<JObject> operations, string message,
                                                CancellationToken cancellation = default)
        {
            var body = new JObject
            {
                ["base_revision_id"] = baseRevisionId,
                ["operations"] = new JArray(operations),
                ["message"] = message ?? "",
            };
            var json = await SendJsonAsync(Request("POST", "/revisions", body), retry: false, cancellation);
            return ParseRevision((JObject)json["revision"]);
        }

        /// <summary>Download an asset from its signed link (no Authorization header is sent there).</summary>
        public async Task<byte[]> DownloadAsync(AssetInfo asset, long maxBytes, CancellationToken cancellation = default)
        {
            if (asset.Bytes > maxBytes) throw new RealityApiException(413, "too_large", $"{asset.OriginalName ?? asset.Id} is too large to load.");
            var spec = new HttpRequestSpec { Url = Connection.Resolve(asset.DownloadUrl), TimeoutSeconds = 300 };
            for (var attempt = 0; ; attempt++)
            {
                var response = await _http.SendAsync(spec, cancellation);
                if (response.NetworkError == null && response.Status == 200)
                {
                    if (response.Body.LongLength > maxBytes) throw new RealityApiException(413, "too_large", "Asset is larger than allowed.");
                    return response.Body;
                }
                var transient = response.NetworkError != null || response.Status >= 500;
                if (!transient || attempt + 1 >= MaxGetAttempts)
                    throw new RealityApiException(response.Status, "download_failed",
                        response.Status == 404 ? "The download link expired. Reload the project." : "Could not download a 3D asset.");
                await Delay(attempt);
            }
        }

        async Task<JObject> SendJsonAsync(HttpRequestSpec spec, bool retry, CancellationToken cancellation)
        {
            for (var attempt = 0; ; attempt++)
            {
                cancellation.ThrowIfCancellationRequested();
                var response = await _http.SendAsync(spec, cancellation);
                var transient = response.NetworkError != null || response.Status >= 500 || response.Status == 429;
                if (transient && retry && attempt + 1 < MaxGetAttempts)
                {
                    await Delay(attempt);
                    continue;
                }
                if (response.NetworkError != null)
                    throw new RealityApiException(0, "network", "Cannot reach the Lionex server. Check your connection.");

                JObject json;
                try { json = JObject.Parse(response.Text); }
                catch (JsonException)
                {
                    throw new RealityApiException(response.Status, "bad_response", $"Unexpected server response ({response.Status}).");
                }
                if (response.Status >= 200 && response.Status < 300) return json;

                var code = (string)json["code"] ?? "error";
                var message = (string)json["error"] ?? $"Request failed ({response.Status}).";
                if (response.Status == 409 && code == "revision_conflict")
                    throw new RevisionConflictException((long?)json["current_revision_id"] ?? 0, message);
                if (response.Status == 401)
                    message = "The access key is invalid or expired. Create a new one in Reality Studio.";
                throw new RealityApiException(response.Status, code, message);
            }
        }

        internal static Revision ParseRevision(JObject r) => new Revision
        {
            Id = (long)r["id"],
            Number = (int)r["number"],
            Source = (string)r["source"],
            Message = (string)r["message"],
            Scene = new SceneDocument((JObject)r["scene"]),
        };

        internal static ProjectSnapshot ParseSnapshot(JObject json)
        {
            var project = (JObject)json["project"];
            var catalog = json["catalog"] as JObject ?? new JObject();
            return new ProjectSnapshot
            {
                ProjectId = (string)project["id"],
                Title = (string)project["title"],
                SpaceType = (string)project["space_type"],
                Revision = ParseRevision((JObject)json["revision"]),
                Assets = (json["assets"] as JArray ?? new JArray()).OfType<JObject>().Select(a => new AssetInfo
                {
                    Id = (string)a["id"],
                    Kind = (string)a["kind"],
                    MimeType = (string)a["mime_type"],
                    OriginalName = (string)a["original_name"],
                    Bytes = (long?)a["bytes"] ?? 0,
                    DownloadUrl = (string)a["download_url"],
                }).ToDictionary(a => a.Id),
                Furniture = (catalog["furniture"] as JArray ?? new JArray()).OfType<JObject>().Select(f => new CatalogItem
                {
                    CatalogId = (string)f["catalog_id"],
                    Name = (string)f["name"],
                    Category = (string)f["category"],
                    Size = SceneDocument.ReadVec3(f["size"], Vec3.One),
                    DefaultMaterial = (string)f["material"],
                    ModelUrl = (string)f["model_url"],
                }).ToList(),
                MaterialPresets = (catalog["materials"] as JArray ?? new JArray()).OfType<JObject>()
                    .Select(m => MaterialDef.From((string)m["id"], m)).ToList(),
            };
        }
    }
}
