using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;

namespace Lionex.Reality.Core
{
    public enum CommitOutcome { Applied, Conflict, Rejected, Failed, Busy }

    public sealed class CommitResult
    {
        public CommitOutcome Outcome { get; }
        public string Message { get; }
        public CommitResult(CommitOutcome outcome, string message) { Outcome = outcome; Message = message; }
    }

    /// <summary>
    /// Owns the client's view of one project. Edits are sent one batch at a time
    /// against the revision currently shown; the scene only changes when the
    /// server returns a new revision. On a 409 conflict the latest project is
    /// reloaded and the edit is NOT re-applied blindly (the user decides again).
    /// Not thread-safe by design: call from the Unity main thread.
    /// </summary>
    public sealed class EditSession
    {
        readonly RealityApiClient _api;
        bool _busy;

        public ProjectSnapshot Snapshot { get; private set; }
        public Revision Current => Snapshot?.Revision;
        public bool IsBusy => _busy;

        /// <summary>Raised after a new revision is shown (load, commit or reload).</summary>
        public event Action<Revision> RevisionChanged;
        /// <summary>Raised with a user-facing status line.</summary>
        public event Action<string> Status;

        public EditSession(RealityApiClient api) { _api = api ?? throw new ArgumentNullException(nameof(api)); }

        public async Task LoadAsync(CancellationToken cancellation = default)
        {
            Snapshot = await _api.GetProjectAsync(cancellation);
            Status?.Invoke($"Loaded “{Snapshot.Title}” · revision {Current.Number}");
            RevisionChanged?.Invoke(Current);
        }

        public async Task<CommitResult> CommitAsync(IReadOnlyList<JObject> operations, string message,
                                                    CancellationToken cancellation = default)
        {
            if (Snapshot == null) throw new InvalidOperationException("Load the project first.");
            if (operations == null || operations.Count == 0) return new CommitResult(CommitOutcome.Rejected, "Nothing to save.");
            if (_busy) return new CommitResult(CommitOutcome.Busy, "Still saving the previous change…");
            _busy = true;
            Status?.Invoke("Saving…");
            try
            {
                var revision = await _api.CommitAsync(Current.Id, operations, message, cancellation);
                Snapshot.Revision = revision;
                RevisionChanged?.Invoke(revision);
                Status?.Invoke($"Saved · revision {revision.Number}");
                return new CommitResult(CommitOutcome.Applied, "Saved");
            }
            catch (RevisionConflictException)
            {
                const string note = "The scene was changed elsewhere (for example in the browser). Loaded the latest version.";
                try { await LoadAsync(cancellation); } catch (RealityApiException) { /* keep old view */ }
                Status?.Invoke(note);
                return new CommitResult(CommitOutcome.Conflict, note);
            }
            catch (RealityApiException error) when (error.Status == 422)
            {
                Status?.Invoke(error.Message);
                RevisionChanged?.Invoke(Current); // snap the view back to the server's scene
                return new CommitResult(CommitOutcome.Rejected, error.Message);
            }
            catch (RealityApiException error)
            {
                Status?.Invoke(error.Message);
                RevisionChanged?.Invoke(Current);
                return new CommitResult(CommitOutcome.Failed, error.Message);
            }
            finally
            {
                _busy = false;
            }
        }
    }
}
