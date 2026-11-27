using System;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace Lionex.Reality.Core
{
    public sealed class PairingTicket
    {
        /// <summary>Code to show to the user, e.g. "K7QF-9MZD".</summary>
        public string Code { get; set; }
        /// <summary>Secret kept on the device; proves this device started the pairing.</summary>
        public string DeviceSecret { get; set; }
        public DateTime ExpiresAtUtc { get; set; }
        public int PollIntervalSeconds { get; set; }
    }

    /// <summary>
    /// Pairs a headset with a project without typing a key: the headset shows a short
    /// code, the user enters it in Reality Studio, and the headset receives a normal
    /// short-lived client token (see services/reality/pairing.py).
    /// </summary>
    public sealed class PairingClient
    {
        readonly IHttpTransport _http;
        public string ApiBase { get; }
        public Func<TimeSpan, CancellationToken, Task> Wait { get; set; } = (t, c) => Task.Delay(t, c);
        public Func<DateTime> UtcNow { get; set; } = () => DateTime.UtcNow;

        public PairingClient(string apiBase, IHttpTransport http)
        {
            ApiBase = ConnectionInfo.ValidateApiBase(apiBase);
            _http = http ?? throw new ArgumentNullException(nameof(http));
        }

        public async Task<PairingTicket> StartAsync(string deviceLabel, CancellationToken cancellation = default)
        {
            var (status, json) = await PostAsync("/pair/start", new JObject { ["device_label"] = deviceLabel ?? "" }, cancellation);
            if (status != 201) throw Error(status, json);
            return new PairingTicket
            {
                Code = (string)json["code"],
                DeviceSecret = (string)json["device_secret"],
                ExpiresAtUtc = UtcNow().AddSeconds((int?)json["expires_in"] ?? 600),
                PollIntervalSeconds = Math.Max(1, (int?)json["poll_interval"] ?? 3),
            };
        }

        /// <summary>
        /// Polls until the user confirms the code, then returns the connection.
        /// Throws RealityApiException when the code expires or is invalidated.
        /// </summary>
        public async Task<ConnectionInfo> WaitForConfirmationAsync(PairingTicket ticket, CancellationToken cancellation = default)
        {
            var transientFailures = 0;
            while (true)
            {
                cancellation.ThrowIfCancellationRequested();
                if (UtcNow() > ticket.ExpiresAtUtc.AddSeconds(30))
                    throw new RealityApiException(410, "pairing_expired", "The code expired. Start pairing again.");
                long status;
                JObject json;
                try
                {
                    (status, json) = await PostAsync("/pair/poll", new JObject { ["device_secret"] = ticket.DeviceSecret }, cancellation);
                    transientFailures = 0;
                }
                catch (RealityApiException error) when (error.Code == "network" && ++transientFailures < 5)
                {
                    await Wait(TimeSpan.FromSeconds(ticket.PollIntervalSeconds * 2), cancellation);
                    continue;
                }
                if (status == 200 && (string)json["status"] == "paired")
                    return new ConnectionInfo((string)json["api_base"], (string)json["project_id"], (string)json["token"]);
                if (status != 202 && status != 429) throw Error(status, json);
                await Wait(TimeSpan.FromSeconds(ticket.PollIntervalSeconds), cancellation);
            }
        }

        async Task<(long, JObject)> PostAsync(string path, JObject body, CancellationToken cancellation)
        {
            var spec = new HttpRequestSpec { Method = "POST", Url = ApiBase + path, Body = Encoding.UTF8.GetBytes(body.ToString(Formatting.None)) };
            spec.Headers["Content-Type"] = "application/json";
            spec.Headers["Accept"] = "application/json";
            var response = await _http.SendAsync(spec, cancellation);
            if (response.NetworkError != null)
                throw new RealityApiException(0, "network", "Cannot reach the Lionex server. Check the headset's Wi-Fi.");
            try { return (response.Status, JObject.Parse(response.Text)); }
            catch (JsonException) { throw new RealityApiException(response.Status, "bad_response", $"Unexpected server response ({response.Status})."); }
        }

        static RealityApiException Error(long status, JObject json) =>
            new RealityApiException(status, (string)json["code"] ?? "error", (string)json["error"] ?? $"Pairing failed ({status}).");
    }
}
