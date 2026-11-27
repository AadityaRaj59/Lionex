using System.Threading;
using System.Threading.Tasks;
using Lionex.Reality.Core;
using UnityEngine.Networking;

namespace Lionex.Reality
{
    /// <summary>IHttpTransport backed by UnityWebRequest. Must be used from the main thread.</summary>
    public sealed class UnityHttpTransport : IHttpTransport
    {
        public async Task<HttpResponseData> SendAsync(HttpRequestSpec spec, CancellationToken cancellation)
        {
            using (var request = new UnityWebRequest(spec.Url, spec.Method))
            {
                request.downloadHandler = new DownloadHandlerBuffer();
                if (spec.Body != null) request.uploadHandler = new UploadHandlerRaw(spec.Body);
                foreach (var header in spec.Headers) request.SetRequestHeader(header.Key, header.Value);
                request.timeout = spec.TimeoutSeconds;
                request.redirectLimit = 0; // signed links and the API never redirect

                var operation = request.SendWebRequest();
                while (!operation.isDone)
                {
                    if (cancellation.IsCancellationRequested)
                    {
                        request.Abort();
                        cancellation.ThrowIfCancellationRequested();
                    }
                    await Task.Yield();
                }

                var noResponse = request.result == UnityWebRequest.Result.ConnectionError
                              || request.result == UnityWebRequest.Result.DataProcessingError;
                return new HttpResponseData
                {
                    Status = request.responseCode,
                    Body = request.downloadHandler.data,
                    NetworkError = noResponse ? request.error : null,
                };
            }
        }
    }
}
