import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { jobsApi } from "../api/jobs";
import ToolShell from "../components/ToolShell";
import { useJobStore } from "../stores/jobStore";

export default function PickPage() {
  const navigate = useNavigate();
  const setJob = useJobStore((s) => s.setJob);
  const [path, setPath] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [resumeHint, setResumeHint] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function pickSource() {
    setError(null);
    setLoading(true);
    try {
      const { path: picked } = await jobsApi.pickFolder("Choose Source folder");
      if (picked) {
        setPath(picked);
        const resumable = await jobsApi.resumeCheck(picked);
        setResumeHint(resumable ? "You can Resume this Job." : null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not open folder picker.");
    } finally {
      setLoading(false);
    }
  }

  async function startJob() {
    setError(null);
    setLoading(true);
    try {
      const valid = await jobsApi.validatePath(path.trim());
      if (!valid.valid) {
        setError(valid.error ?? "Invalid folder.");
        return;
      }
      const job = await jobsApi.create(path.trim());
      setJob(job);
      if (job.can_resume && job.status === "scanned") {
        navigate(`/job/${job.id}/review`);
      } else {
        navigate(`/job/${job.id}/scan`);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start Job.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <ToolShell>
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 p-8">
        <header>
          <h1 className="text-3xl font-bold text-warm-brown">Photohunter</h1>
          <p className="mt-2 text-warm-muted">Scan finds people. Nothing moves yet.</p>
        </header>

        <section className="warm-card p-6 flex flex-col gap-4">
          <label className="text-sm font-semibold text-warm-brown-soft">Source</label>
          <input
            className="warm-input"
            placeholder="/path/to/photos"
            value={path}
            onChange={(e) => setPath(e.target.value)}
          />
          <div className="flex flex-wrap gap-3">
            <button type="button" className="warm-btn warm-btn-secondary" onClick={pickSource} disabled={loading}>
              Choose Source
            </button>
            <button
              type="button"
              className="warm-btn warm-btn-primary"
              onClick={startJob}
              disabled={loading || !path.trim()}
            >
              Start Scan
            </button>
          </div>
          {resumeHint && <p className="text-sm text-warm-body">{resumeHint}</p>}
          {error && <p className="text-sm text-warm-coral">{error}</p>}
        </section>
      </main>
    </ToolShell>
  );
}
