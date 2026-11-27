using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using NUnit.Framework;

namespace Lionex.Reality.Core.Tests
{
    /// <summary>
    /// Engine-free tests for the Reality core. They run in the Unity Test Runner (EditMode)
    /// and also under plain `dotnet test` (see Tests/DotNet), because Core has no UnityEngine reference.
    /// real_revision.json is an actual revision exported from the Lionex server.
    /// </summary>
    public class CoreTests
    {
        const string Token = "eyJ1IjoiYWxpY2UiLCJwIjoicHJqX3gifQ.signature-part-xyz";

        static string Fixture([CallerFilePath] string here = "") =>
            File.ReadAllText(Path.Combine(Path.GetDirectoryName(here), "real_revision.json"));

        static ConnectionInfo Conn() => new ConnectionInfo("https://lionex.example/reality/api/client", "prj_abc123", Token);

        // ------------------------------------------------------- connection

        [Test]
        public void ParsesCopyAllText()
        {
            var info = ConnectionInfo.Parse($"server=http://127.0.0.1:5000/reality/api/client\nproject=prj_abc123\ntoken={Token}\n");
            Assert.AreEqual("http://127.0.0.1:5000/reality/api/client", info.ApiBase);
            Assert.AreEqual("prj_abc123", info.ProjectId);
            Assert.That(info.ToString(), Does.Not.Contain(Token), "the token must never be printed");
        }

        [TestCase("server=http://lionex.example/reality/api/client\nproject=prj_a\ntoken=" + Token)] // plain HTTP, not localhost
        [TestCase("server=https://lionex.example/api\nproject=prj_a\ntoken=" + Token)]               // wrong path
        [TestCase("server=https://lionex.example/reality/api/client\nproject=abc\ntoken=" + Token)]  // bad project id
        [TestCase("server=https://lionex.example/reality/api/client\nproject=prj_a\ntoken=short")]   // bad token
        [TestCase("")]
        public void RejectsBadConnectionText(string text)
        {
            Assert.Throws<FormatException>(() => ConnectionInfo.Parse(text));
        }

        [Test]
        public void ResolvesRelativeDownloadLinks()
        {
            Assert.AreEqual("https://lionex.example/reality/files/abc", Conn().Resolve("/reality/files/abc"));
        }

        // ------------------------------------------------------- coordinates

        [Test]
        public void PositionMirrorsZ()
        {
            var u = CoordinateConversion.PositionToUnity(new Vec3(1, 2, 3));
            Assert.AreEqual(new Vec3(1, 2, -3), u);
            Assert.AreEqual(new Vec3(1, 2, 3), CoordinateConversion.PositionFromUnity(u));
        }

        [Test]
        public void YawOf90InSceneIsMinus90InUnity()
        {
            // three.js +90° about Y turns +X toward -Z; after mirroring Z that is Unity's -90° yaw.
            var q = CoordinateConversion.RotationToUnity(new Vec3(0, 90, 0));
            var halfAngle = Math.Atan2(q.Y, q.W) * 2 * 180 / Math.PI;
            Assert.AreEqual(-90, halfAngle, 1e-6);
            Assert.AreEqual(0, q.X, 1e-9);
            Assert.AreEqual(0, q.Z, 1e-9);
        }

        [Test]
        public void RotationRoundTripsForManyAngles()
        {
            var random = new Random(7);
            for (var i = 0; i < 500; i++)
            {
                // XYZ Euler is unique when the middle (Y) angle is inside (-90°, 90°).
                var e = new Vec3(random.Next(-179, 180), random.Next(-89, 90), random.Next(-179, 180));
                var back = CoordinateConversion.RotationFromUnity(CoordinateConversion.RotationToUnity(e));
                Assert.AreEqual(e.X, back.X, 1e-2, $"x for {e}");
                Assert.AreEqual(e.Y, back.Y, 1e-2, $"y for {e}");
                Assert.AreEqual(e.Z, back.Z, 1e-2, $"z for {e}");
            }
        }

        [Test]
        public void CleanRemovesNegativeZeroAndNoise()
        {
            Assert.AreEqual("0", CoordinateConversion.Clean(-0.0000001).ToString(System.Globalization.CultureInfo.InvariantCulture));
            Assert.AreEqual(1.235, CoordinateConversion.Clean(1.23456));
        }

        // ------------------------------------------------------------ scene

        [Test]
        public void ReadsARealServerRevision()
        {
            var revision = JObject.Parse(Fixture());
            var scene = new SceneDocument((JObject)revision["scene"]);
            Assert.AreEqual("bedroom", scene.SpaceType);
            Assert.AreEqual(4.2, scene.Dimensions.Width, 1e-9);
            Assert.AreEqual("user", scene.Dimensions.Source);
            Assert.AreEqual(3, scene.Objects.Count);
            var bed = scene.Objects.Single(o => o.CatalogId == "bed_king");
            Assert.AreEqual(90, bed.RotationDeg.Y);
            Assert.AreEqual("catalog", bed.SizeSource);
            Assert.AreEqual("walnut_wood", bed.Material);
            Assert.IsNotNull(scene.ResolveMaterial("walnut_wood"));
            Assert.AreEqual("marble_white", scene.SurfaceMaterials["floor"]);
            Assert.IsFalse(scene.Environment.HasReconstruction);
            Assert.AreEqual(2, scene.Lights.Count);
        }

        [Test]
        public void RefusesNewerSceneVersions()
        {
            var raw = (JObject)JObject.Parse(Fixture())["scene"];
            raw["version"] = 99;
            Assert.Throws<FormatException>(() => new SceneDocument(raw));
        }

        [Test]
        public void TransformOpIsTidy()
        {
            var op = SceneOps.Transform("obj_x1234", new Vec3(1.00000001, 0, -0.0000001), new Vec3(0, 90, 0), Vec3.One);
            Assert.AreEqual("transform_object", (string)op["op"]);
            Assert.AreEqual("[1.0,0.0,0.0]", op["position"].ToString(Newtonsoft.Json.Formatting.None));
        }

        // ---------------------------------------------------------- client

        sealed class FakeHttp : IHttpTransport
        {
            public readonly Queue<HttpResponseData> Responses = new Queue<HttpResponseData>();
            public readonly List<HttpRequestSpec> Requests = new List<HttpRequestSpec>();

            public void Enqueue(long status, string body) =>
                Responses.Enqueue(new HttpResponseData { Status = status, Body = Encoding.UTF8.GetBytes(body) });

            public Task<HttpResponseData> SendAsync(HttpRequestSpec request, CancellationToken cancellation)
            {
                Requests.Add(request);
                return Task.FromResult(Responses.Dequeue());
            }
        }

        static string ProjectJson(long revisionId = 10)
        {
            var revision = JObject.Parse(Fixture());
            revision["id"] = revisionId;
            return new JObject
            {
                ["success"] = true,
                ["project"] = new JObject { ["id"] = "prj_abc123", ["title"] = "Bedroom", ["space_type"] = "bedroom" },
                ["revision"] = revision,
                ["assets"] = new JArray(),
                ["catalog"] = new JObject
                {
                    ["furniture"] = new JArray(new JObject { ["catalog_id"] = "desk", ["name"] = "Desk", ["category"] = "table", ["size"] = new JArray(1.4, 0.75, 0.7), ["material"] = "oak_wood", ["model_url"] = "/static/reality/models/kenney-furniture/desk.glb" }),
                    ["materials"] = new JArray(new JObject { ["id"] = "oak_wood", ["name"] = "Oak", ["color"] = "#B8875A", ["roughness"] = 0.55, ["metalness"] = 0 }),
                },
            }.ToString();
        }

        static RealityApiClient Client(FakeHttp http) => new RealityApiClient(Conn(), http) { Delay = _ => Task.CompletedTask };

        [Test]
        public void GetProjectSendsBearerAndRetriesTransientErrors()
        {
            var http = new FakeHttp();
            http.Enqueue(503, "{\"success\":false}");
            http.Enqueue(200, ProjectJson());
            var snapshot = Client(http).GetProjectAsync().GetAwaiter().GetResult();
            Assert.AreEqual(2, http.Requests.Count);
            Assert.AreEqual("Bearer " + Token, http.Requests[0].Headers["Authorization"]);
            Assert.AreEqual("https://lionex.example/reality/api/client/project", http.Requests[0].Url);
            Assert.AreEqual(3, snapshot.Revision.Scene.Objects.Count);
            Assert.AreEqual("Desk", snapshot.Furniture[0].Name);
            Assert.AreEqual("/static/reality/models/kenney-furniture/desk.glb", snapshot.Furniture[0].ModelUrl);
            Assert.AreEqual("oak_wood", snapshot.Furniture[0].DefaultMaterial);
            Assert.AreEqual("https://lionex.example/static/reality/models/kenney-furniture/desk.glb",
                            Conn().Resolve(snapshot.Furniture[0].ModelUrl));
        }

        [Test]
        public void ExpiredTokenGivesAClearMessage()
        {
            var http = new FakeHttp();
            http.Enqueue(401, "{\"success\":false,\"code\":\"token_invalid\",\"error\":\"Token expired\"}");
            var error = Assert.Throws<RealityApiException>(() => Client(http).GetProjectAsync().GetAwaiter().GetResult());
            Assert.AreEqual(401, error.Status);
            Assert.That(error.Message, Does.Contain("expired"));
        }

        [Test]
        public void CommitIsNeverRetriedAndMapsConflicts()
        {
            var http = new FakeHttp();
            http.Enqueue(409, "{\"success\":false,\"code\":\"revision_conflict\",\"error\":\"changed\",\"current_revision_id\":42}");
            var error = Assert.Throws<RevisionConflictException>(() =>
                Client(http).CommitAsync(10, new[] { SceneOps.Remove("obj_x1234") }, "m").GetAwaiter().GetResult());
            Assert.AreEqual(42, error.CurrentRevisionId);
            Assert.AreEqual(1, http.Requests.Count);
            var body = JObject.Parse(Encoding.UTF8.GetString(http.Requests[0].Body));
            Assert.AreEqual(10, (long)body["base_revision_id"]);
            Assert.AreEqual("remove_object", (string)body["operations"][0]["op"]);
        }

        [Test]
        public void SessionReloadsOnConflictAndDoesNotReapply()
        {
            var http = new FakeHttp();
            http.Enqueue(200, ProjectJson(10));
            var session = new EditSession(Client(http));
            session.LoadAsync().GetAwaiter().GetResult();
            http.Enqueue(409, "{\"success\":false,\"code\":\"revision_conflict\",\"error\":\"changed\",\"current_revision_id\":11}");
            http.Enqueue(200, ProjectJson(11));
            var result = session.CommitAsync(new[] { SceneOps.Remove("obj_x1234") }, "m").GetAwaiter().GetResult();
            Assert.AreEqual(CommitOutcome.Conflict, result.Outcome);
            Assert.AreEqual(11, session.Current.Id);
            Assert.AreEqual(3, http.Requests.Count, "load, failed commit, reload: no blind retry");
        }

        [Test]
        public void SessionAppliesServerRevisionOnSuccess()
        {
            var http = new FakeHttp();
            http.Enqueue(200, ProjectJson(10));
            var session = new EditSession(Client(http));
            session.LoadAsync().GetAwaiter().GetResult();
            var revision = JObject.Parse(Fixture());
            revision["id"] = 12;
            revision["number"] = 9;
            http.Enqueue(201, new JObject { ["success"] = true, ["revision"] = revision }.ToString());
            Revision seen = null;
            session.RevisionChanged += r => seen = r;
            var result = session.CommitAsync(new[] { SceneOps.Remove("obj_x1234") }, "m").GetAwaiter().GetResult();
            Assert.AreEqual(CommitOutcome.Applied, result.Outcome);
            Assert.AreEqual(12, session.Current.Id);
            Assert.AreSame(session.Current, seen);
        }

        [Test]
        public void DownloadRefusesOversizedAssets()
        {
            var asset = new AssetInfo { Id = "ast_1", Bytes = 10_000, DownloadUrl = "/reality/files/t" };
            var error = Assert.Throws<RealityApiException>(() => Client(new FakeHttp()).DownloadAsync(asset, 1_000).GetAwaiter().GetResult());
            Assert.AreEqual(413, error.Status);
        }

        // --------------------------------------------------------- pairing

        [Test]
        public void PairingShowsCodeThenConnectsOnceConfirmed()
        {
            var http = new FakeHttp();
            http.Enqueue(201, "{\"success\":true,\"code\":\"K7QF-9MZD\",\"device_secret\":\"secret-secret-secret-secret\",\"expires_in\":600,\"poll_interval\":3}");
            http.Enqueue(202, "{\"success\":true,\"status\":\"pending\"}");
            http.Enqueue(202, "{\"success\":true,\"status\":\"pending\"}");
            http.Enqueue(200, "{\"success\":true,\"status\":\"paired\",\"token\":\"" + Token + "\",\"project_id\":\"prj_abc123\",\"api_base\":\"https://lionex.example/reality/api/client\"}");
            var waits = 0;
            var pairing = new PairingClient("https://lionex.example/reality/api/client", http) { Wait = (t, c) => { waits++; return Task.CompletedTask; } };
            var ticket = pairing.StartAsync("Quest 3").GetAwaiter().GetResult();
            Assert.AreEqual("K7QF-9MZD", ticket.Code);
            var connection = pairing.WaitForConfirmationAsync(ticket).GetAwaiter().GetResult();
            Assert.AreEqual("prj_abc123", connection.ProjectId);
            Assert.AreEqual(Token, connection.Token);
            Assert.AreEqual(2, waits);
            Assert.That(http.Requests.All(r => !r.Headers.ContainsKey("Authorization")), "pairing never sends a token");
            Assert.That(Encoding.UTF8.GetString(http.Requests[1].Body), Does.Contain("secret-secret-secret-secret"));
        }

        [Test]
        public void PairingStopsWhenTheCodeExpires()
        {
            var http = new FakeHttp();
            http.Enqueue(410, "{\"success\":false,\"code\":\"pairing_expired\",\"error\":\"The code expired.\"}");
            var pairing = new PairingClient("https://lionex.example/reality/api/client", http) { Wait = (t, c) => Task.CompletedTask };
            var ticket = new PairingTicket { Code = "AAAA-BBBB", DeviceSecret = "s", ExpiresAtUtc = DateTime.UtcNow.AddMinutes(5), PollIntervalSeconds = 1 };
            var error = Assert.Throws<RealityApiException>(() => pairing.WaitForConfirmationAsync(ticket).GetAwaiter().GetResult());
            Assert.AreEqual("pairing_expired", error.Code);
        }

        [Test]
        public void PairingRefusesPlainHttpServers()
        {
            Assert.Throws<FormatException>(() => new PairingClient("http://lionex.example/reality/api/client", new FakeHttp()));
        }
    }
}
