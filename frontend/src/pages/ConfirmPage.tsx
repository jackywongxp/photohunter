import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { jobsApi } from "../api/jobs";
import ToolShell from "../components/ToolShell";
import { footerLine } from "../lib/match";
import { useJobStore } from "../stores/jobStore";

export default function ConfirmPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const { review, setReview } = useJobStore();
  const [destination, setDestination] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [executing, setExecuting] = useState(false);

  useEffect(() => {
    if (!jobId) return;
    jobsApi.review(jobId).then(setReview).catch(() => undefined);
  }, [jobId, setReview]);

  if (!review || !jobId) {
    return (
      <ToolShell>
        <main className="p-8">Loading…</main>
      </ToolShell>
    );
  }

  const source = review.job.source_path;
  const archivePath = `${source}/_archive`;
  const badPath = `${source}/_bad`;

  async function pickDestination() {
    const { path } = await jobsApi.pickFolder("Choose Destination folder");
    if (path) setDestination(path);
  }

  async function confirmExecute() {
    setError(null);
    setExecuting(true);
    try {
      const valid = await jobsApi.validatePath(destination.trim());
      if (!valid.valid) {
        setError(valid.error ?? "Invalid Destination.");
        return;
      }
      const result = await jobsApi.execute(jobId, destination.trim());
      navigate(`/job/${jobId}/done`, {
        state: { result, destination: destination.trim(), source },
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Execute failed.");
    } finally {
      setExecuting(false);
    }
  }

  return (
    <ToolShell>
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 p-8">
        <h1 className="text-2xl font-bold text-warm-brown">Confirm & Execute</h1>

        <section className="warm-card p-6 flex flex-col gap-4">
          <p className="font-semibold text-warm-body">{footerLine(review.counts)}</p>

          <div>
            <p className="text-sm text-warm-muted mb-1">Archive (unmatched)</p>
            <p className="text-sm font-mono text-warm-body">{archivePath}</p>
          </div>
          <div>
            <p className="text-sm text-warm-muted mb-1">Bad (Excluded)</p>
            <p className="text-sm font-mono text-warm-body">{badPath}</p>
          </div>

          <div>
            <label className="text-sm font-semibold text-warm-brown-soft">Destination</label>
            <input
              className="warm-input mt-2"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="/path/to/destination"
            />
            <button
              type="button"
              className="warm-btn warm-btn-secondary mt-2"
              onClick={pickDestination}
            >
              Choose Destination
            </button>
          </div>

          {destination.startsWith(source) && (
            <p className="text-sm text-warm-body">
              Photos already in Destination will be ignored.
            </p>
          )}

          {error && <p className="text-sm text-warm-coral">{error}</p>}

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              className="warm-btn warm-btn-ghost"
              onClick={() => navigate(`/job/${jobId}/review`)}
            >
              Back
            </button>
            <button
              type="button"
              className="warm-btn warm-btn-primary"
              disabled={!destination.trim() || executing}
              onClick={confirmExecute}
            >
              {executing ? "Executing…" : "Confirm & Execute"}
            </button>
          </div>
        </section>
      </main>
    </ToolShell>
  );
}
