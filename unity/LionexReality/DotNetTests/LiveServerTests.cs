using System;
using System.Linq;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Lionex.Reality.Core;
using NUnit.Framework;

namespace Lionex.Reality.Core.LiveTests
{
    /// <summary>
    /// End-to-end checks of the Unity core against a REAL Lionex server (never production).
    /// Skipped unless REALITY_LIVE_CONNECTION holds the "Copy all" text of a disposable project:
    ///   $env:REALITY_LIVE_CONNECTION = "server=http://127.0.0.1:5057/reality/api/client`nproject=prj_…`ntoken=…"
    /// Each test commits real revisions to that project.
    /// </summary>
    [TestFixture, NonParallelizable]
    public class LiveServerTests
    {
        sealed class HttpClientTransport : IHttpTransport
        {
            static readonly HttpClient Client = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false });

            public async Task<HttpResponseData> SendAsync(HttpRequestSpec spec, CancellationToken cancellation)
            {
                using var request = new HttpRequestMessage(new HttpMethod(spec.Method), spec.Url);
                if (spec.Body != null)
                {
                    request.Content = new ByteArrayContent(spec.Body);
                    request.Content.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/json");
                }
                foreach (var header in spec.Headers.Where(h => h.Key != "Content-Type"))
                    request.Headers.TryAddWithoutValidation(header.Key, header.Value);
                try
                {
                    using var response = await Client.SendAsync(request, cancellation);
                    return new HttpResponseData { Status = (long)response.StatusCode, Body = await response.Content.ReadAsByteArrayAsync() };
                }
                catch (HttpRequestException error)
                {
                    return new HttpResponseData { NetworkError = error.Message };
                }
            }
        }

        RealityApiClient _api;

        [SetUp]
        public void Connect()
        {
            var text = Environment.GetEnvironmentVariable("REALITY_LIVE_CONNECTION");
            if (string.IsNullOrWhiteSpace(text)) Assert.Ignore("REALITY_LIVE_CONNECTION not set; live tests skipped.");
            _api = new RealityApiClient(ConnectionInfo.Parse(text.Replace("`n", "\n")), new HttpClientTransport());
        }

        [Test]
        public async Task LoadsTheProjectAndCatalog()
        {
            var snapshot = await _api.GetProjectAsync();
            Assert.That(snapshot.ProjectId, Does.StartWith("prj_"));
            Assert.That(snapshot.Furniture.Count, Is.GreaterThan(10));
            Assert.That(snapshot.MaterialPresets.Any(m => m.Id == "marble_white"));
            Assert.That(snapshot.Revision.Scene, Is.Not.Null);
            // Catalog models are downloadable as real GLB files from the same server.
            var bed = snapshot.Furniture.Single(f => f.CatalogId == "bed_king");
            Assert.That(bed.ModelUrl, Does.EndWith(".glb"));
            var bytes = await _api.DownloadAsync(new AssetInfo { Id = "catalog:bed_king", DownloadUrl = bed.ModelUrl }, 10_000_000);
            Assert.AreEqual("glTF", System.Text.Encoding.ASCII.GetString(bytes, 0, 4));
        }

        [Test]
        public async Task AddRotateRemoveRoundTripsThroughTheServer()
        {
            var session = new EditSession(_api);
            await session.LoadAsync();
            var before = session.Current.Scene.Objects.Count;

            // Add a desk at scene (1.5, 0, -2) facing yaw 45°.
            var add = await session.CommitAsync(new[] { SceneOps.AddCatalogObject("desk", new Vec3(1.5, 0, -2), new Vec3(0, 45, 0)) }, "Live test: add desk");
            Assert.AreEqual(CommitOutcome.Applied, add.Outcome, add.Message);
            var desk = session.Current.Scene.Objects.Last();
            Assert.AreEqual("desk", desk.CatalogId);
            Assert.AreEqual(new Vec3(1.5, 0, -2), desk.Position);
            Assert.AreEqual(45, desk.RotationDeg.Y, 1e-9);

            // Simulate a Unity drag: Unity-space pose -> scene-space op -> server -> back.
            var unityPos = CoordinateConversion.PositionToUnity(new Vec3(0.25, 0, 1.0));
            var unityRot = CoordinateConversion.RotationToUnity(new Vec3(0, -30, 0));
            var op = SceneOps.Transform(desk.Id, CoordinateConversion.PositionFromUnity(unityPos),
                                        CoordinateConversion.RotationFromUnity(unityRot), Vec3.One);
            var move = await session.CommitAsync(new[] { op }, "Live test: move desk");
            Assert.AreEqual(CommitOutcome.Applied, move.Outcome, move.Message);
            var moved = session.Current.Scene.FindObject(desk.Id);
            Assert.AreEqual(new Vec3(0.25, 0, 1.0), moved.Position);
            Assert.AreEqual(-30, moved.RotationDeg.Y, 1e-6);

            var remove = await session.CommitAsync(new[] { SceneOps.Remove(desk.Id) }, "Live test: remove desk");
            Assert.AreEqual(CommitOutcome.Applied, remove.Outcome, remove.Message);
            Assert.AreEqual(before, session.Current.Scene.Objects.Count);
        }

        [Test]
        public async Task StaleRevisionIsAConflictNotAnOverwrite()
        {
            var first = new EditSession(_api);
            var second = new EditSession(_api); // e.g. the browser
            await first.LoadAsync();
            await second.LoadAsync();
            var other = await second.CommitAsync(new[] { SceneOps.AddCatalogObject("plant_tall", new Vec3(-1, 0, -1), Vec3.Zero) }, "Live test: other editor");
            Assert.AreEqual(CommitOutcome.Applied, other.Outcome);
            var stale = await first.CommitAsync(new[] { SceneOps.AddCatalogObject("armchair", new Vec3(1, 0, 1), Vec3.Zero) }, "Live test: stale edit");
            Assert.AreEqual(CommitOutcome.Conflict, stale.Outcome);
            Assert.AreEqual(second.Current.Id, first.Current.Id, "the stale session reloaded the latest revision");
            var plant = first.Current.Scene.Objects.Last();
            await first.CommitAsync(new[] { SceneOps.Remove(plant.Id) }, "Live test: cleanup");
        }

        [Test]
        public async Task ServerRejectsInvalidOperationsAndSessionKeepsItsView()
        {
            var session = new EditSession(_api);
            await session.LoadAsync();
            var current = session.Current.Id;
            var result = await session.CommitAsync(new[] { SceneOps.Remove("obj_doesnotexist") }, "Live test: invalid");
            Assert.AreEqual(CommitOutcome.Rejected, result.Outcome);
            Assert.That(result.Message, Does.Contain("does not exist"));
            Assert.AreEqual(current, session.Current.Id);
        }

        /// <summary>
        /// Full headset pairing against the real server. The "browser" step uses a real session
        /// cookie (REALITY_LIVE_SESSION_COOKIE) and the CSRF token from the workspace page,
        /// exactly like Reality Studio does.
        /// </summary>
        [Test]
        public async Task HeadsetPairingEndToEnd()
        {
            var cookie = Environment.GetEnvironmentVariable("REALITY_LIVE_SESSION_COOKIE");
            if (string.IsNullOrWhiteSpace(cookie)) Assert.Ignore("REALITY_LIVE_SESSION_COOKIE not set.");
            var transport = new HttpClientTransport();
            var pairing = new PairingClient(_api.Connection.ApiBase, transport);
            var ticket = await pairing.StartAsync("Live test headset");
            Assert.That(ticket.Code, Does.Match("^[A-Z2-9]{4}-[A-Z2-9]{4}$"));

            using (var browser = new HttpClient(new HttpClientHandler { UseCookies = false }))
            {
                var origin = _api.Connection.Origin;
                var pageRequest = new HttpRequestMessage(HttpMethod.Get, $"{origin}/reality/projects/{_api.Connection.ProjectId}");
                pageRequest.Headers.Add("Cookie", "session=" + cookie);
                var pageResponse = await browser.SendAsync(pageRequest);
                var page = await pageResponse.Content.ReadAsStringAsync();
                var csrf = System.Text.RegularExpressions.Regex.Match(page, "name=\"csrf-token\" content=\"([^\"]+)\"").Groups[1].Value;
                Assert.That(csrf, Is.Not.Empty, "CSRF token from the workspace page");
                // Like a browser: keep the session cookie the page set (it carries the CSRF secret).
                if (pageResponse.Headers.TryGetValues("Set-Cookie", out var setCookies))
                {
                    var updated = setCookies.FirstOrDefault(c => c.StartsWith("session=", StringComparison.Ordinal));
                    if (updated != null) cookie = updated.Substring("session=".Length).Split(';')[0];
                }

                var claim = new HttpRequestMessage(HttpMethod.Post, $"{origin}/reality/api/projects/{_api.Connection.ProjectId}/pair")
                {
                    Content = new StringContent("{\"code\":\"" + ticket.Code + "\"}", System.Text.Encoding.UTF8, "application/json"),
                };
                claim.Headers.Add("Cookie", "session=" + cookie);
                claim.Headers.Add("X-CSRFToken", csrf);
                claim.Headers.Add("Referer", origin + "/");
                var claimed = await browser.SendAsync(claim);
                Assert.AreEqual(200, (int)claimed.StatusCode, await claimed.Content.ReadAsStringAsync());
            }

            pairing.Wait = (t, c) => Task.Delay(100, c);
            var connection = await pairing.WaitForConfirmationAsync(ticket);
            Assert.AreEqual(_api.Connection.ProjectId, connection.ProjectId);
            var paired = new RealityApiClient(connection, transport);
            var snapshot = await paired.GetProjectAsync();
            Assert.AreEqual(_api.Connection.ProjectId, snapshot.ProjectId);
        }

        [Test]
        public async Task ForgedTokenIsRefused()
        {
            var good = _api.Connection;
            var forged = new RealityApiClient(new ConnectionInfo(good.ApiBase, good.ProjectId, good.Token.Substring(0, good.Token.Length - 4) + "AAAA"),
                                              new HttpClientTransport());
            var error = Assert.ThrowsAsync<RealityApiException>(() => forged.GetProjectAsync());
            Assert.AreEqual(401, error.Status);
            await Task.CompletedTask;
        }
    }
}
