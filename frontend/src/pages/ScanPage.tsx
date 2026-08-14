import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { jobsApi } from "../api/jobs";
import ToolShell from "../components/ToolShell";
import { useJobStore } from "../stores/jobStore";

type ScanEvent = {
  phase: string;
  done: number;
  total: number;
  skipped: number;
  message?: string;
};

export default function ScanPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const setJob = useJobStore((s) => s.setJob);
  const [progress, setProgress] = useState<ScanEvent>({
    phase: "starting",
    done: 0,
    total: 0,
    skipped: 0,
  });
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;

    let cancelled = false;

    async function run() {
      try {
        await jobsApi.startScan(jobId);
        const es = new EventSource(`/api/v1/jobs/${jobId}/scan/stream`);
        es.onmessage = (event) => {
          const data = JSON.parse(event.data) as ScanEvent;
          setProgress(data);
          if (data.phase === "scanned" || data.phase === "done") {
            es.close();
            jobsApi.get(jobId).then((job) => {
              setJob(job);
              if (!cancelled) navigate(`/job/${jobId}/review`);
            });
          }
          if (data.message === "Scan cancelled.") {
            es.close();
          }
        };
        es.onerror = () => {
          es.close();
        };
      } catch (e) {
        setError(e instanceof Error ? e.message : "Scan failed.");
      }
    }

    run();
    return () => {
      cancelled = true;
    };
  }, [jobId, navigate, setJob]);

  async function cancel() {
    if (!jobId) return;
    await jobsApi.cancelScan(jobId);
    navigate("/");
  }

  const label =
    progress.total > 0
      ? `${progress.done} of ${progress.total} Photos scanned`
      : "Preparing Scan…";

  return (
    <ToolShell>
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 p-8">
        <h1 className="text-2xl font-bold text-warm-brown">Scan</h1>
        <section className="warm-card p-6 flex flex-col gap-4">
          <p className="text-lg font-semibold text-warm-body">{label}</p>
          {progress.skipped > 0 && (
            <p className="text-sm text-warm-muted">{progress.skipped} skipped (unreadable or videos)</p>
          )}
          {progress.message && progress.phase === "scanning" && (
            <p className="text-sm text-warm-muted truncate">{progress.message}</p>
          )}
          {error && <p className="text-sm text-warm-coral">{error}</p>}
          <button type="button" className="warm-btn warm-btn-ghost" onClick={cancel}>
            Cancel
          </button>
        </section>
      </main>
    </ToolShell>
  );
}
