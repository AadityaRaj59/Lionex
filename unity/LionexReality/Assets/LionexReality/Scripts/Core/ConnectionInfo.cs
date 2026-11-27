using System;
using System.Collections.Generic;

namespace Lionex.Reality.Core
{
    /// <summary>
    /// Connection details copied from the web workspace ("Open in Unity / VR" → "Copy all").
    /// Format, one per line:  server=https://host/reality/api/client  project=prj_…  token=…
    /// The token is held in memory only; it is never written to disk or PlayerPrefs.
    /// </summary>
    public sealed class ConnectionInfo
    {
        public string ApiBase { get; }
        public string ProjectId { get; }
        public string Token { get; }

        public ConnectionInfo(string apiBase, string projectId, string token)
        {
            ApiBase = ValidateApiBase(apiBase);
            if (string.IsNullOrWhiteSpace(projectId) || !projectId.StartsWith("prj_", StringComparison.Ordinal))
                throw new FormatException("The project id should start with 'prj_'.");
            if (string.IsNullOrWhiteSpace(token) || token.Length < 20)
                throw new FormatException("The access key is missing or incomplete.");
            ProjectId = projectId.Trim();
            Token = token.Trim();
        }

        /// <summary>Parse the "Copy all" text from the web workspace.</summary>
        public static ConnectionInfo Parse(string text)
        {
            if (string.IsNullOrWhiteSpace(text))
                throw new FormatException("Paste the connection details from Lionex Reality Studio.");
            var values = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var rawLine in text.Split('\n'))
            {
                var line = rawLine.Trim();
                var eq = line.IndexOf('=');
                if (eq <= 0) continue;
                values[line.Substring(0, eq).Trim()] = line.Substring(eq + 1).Trim();
            }
            values.TryGetValue("server", out var server);
            values.TryGetValue("project", out var project);
            values.TryGetValue("token", out var token);
            return new ConnectionInfo(server, project, token);
        }

        /// <summary>Validates and normalises a Reality client API base URL (…/reality/api/client).</summary>
        public static string ValidateApiBase(string apiBase)
        {
            if (string.IsNullOrWhiteSpace(apiBase) || !Uri.TryCreate(apiBase.Trim(), UriKind.Absolute, out var uri))
                throw new FormatException("The server address is not a valid URL.");
            var isLocal = uri.IsLoopback;
            if (uri.Scheme != Uri.UriSchemeHttps && !(isLocal && uri.Scheme == Uri.UriSchemeHttp))
                throw new FormatException("The server must use HTTPS (plain HTTP is only allowed for localhost).");
            if (!uri.AbsolutePath.TrimEnd('/').EndsWith("/reality/api/client", StringComparison.Ordinal))
                throw new FormatException("The server address should end with /reality/api/client.");
            return uri.GetLeftPart(UriPartial.Path).TrimEnd('/');
        }

        /// <summary>Origin (scheme://host:port) used to resolve relative download links.</summary>
        public string Origin => new Uri(ApiBase).GetLeftPart(UriPartial.Authority);

        public string Resolve(string urlOrPath)
        {
            if (Uri.TryCreate(urlOrPath, UriKind.Absolute, out var absolute)) return absolute.ToString();
            return Origin + (urlOrPath.StartsWith("/", StringComparison.Ordinal) ? "" : "/") + urlOrPath;
        }

        public override string ToString() => $"{ApiBase} · {ProjectId}"; // never prints the token
    }
}
