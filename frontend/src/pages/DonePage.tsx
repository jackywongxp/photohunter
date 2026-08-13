import { useLocation, useNavigate, useParams } from "react-router-dom";
import type { ExecuteResult } from "../api/types";
import { jobsApi } from "../api/jobs";
import ToolShell from "../components/ToolShell";
import { useJobStore } from "../stores/jobStore";

export default function DonePage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const clear = useJobStore((s) => s.clear);
  const job = useJobStore((s) => s.job);

  const state = location.state as {
    result?: ExecuteResult;
    destination?: string;
    source?: string;
  } | null;
  const result = state?.result;
  const dest = state?.destination ?? job?.destination_path ?? "";
  const source = state?.source ?? job?.source_path ?? "";

  if (!jobId || !result) {
    return (
      <ToolShell>
        <main className="p-8">
          <p>No Execute result. Start a new Job.</p>
          <button type="button" className="warm-btn warm-btn-primary mt-4" onClick={() => navigate("/")}>
            New Job
          </button>
        </main>
      </ToolShell>
    );
  }

  const archivePath = `${source}/_archive`;
  const badPath = `${source}/_bad`;

  async function openFolder(path: string) {
    await jobsApi.openPath(jobId, path);
  }

  async function undo() {
    await jobsApi.undo(jobId);
    navigate(`/job/${jobId}/review`);
  }

  function newJob() {
    clear();
    navigate("/");
  }

  return (
    <ToolShell>
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 p-8">
        <h1 className="text-2xl font-bold text-warm-brown">Done</h1>

        <section className="warm-card p-6 flex flex-col gap-4">
          <p className="text-lg font-semibold text-warm-body">{result.summary}</p>

          {result.skipped_paths.length > 0 && (
            <div>
              <p className="text-sm font-semibold text-warm-brown-soft">Skipped</p>
              <ul className="text-sm text-warm-muted list-disc pl-5">
                {result.skipped_paths.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap gap-3">
            {dest && (
              <button type="button" className="warm-btn warm-btn-secondary" onClick={() => openFolder(dest)}>
                Open Destination
              </button>
            )}
            <button type="button" className="warm-btn warm-btn-secondary" onClick={() => openFolder(archivePath)}>
              Open Archive
            </button>
            <button type="button" className="warm-btn warm-btn-secondary" onClick={() => openFolder(badPath)}>
              Open Bad
            </button>
          </div>

          <div className="flex flex-wrap gap-3 pt-4 border-t border-warm-secondary-border">
            <button type="button" className="warm-btn warm-btn-secondary" onClick={undo}>
              Undo last Execute
            </button>
            <button type="button" className="warm-btn warm-btn-primary" onClick={newJob}>
              New Job
            </button>
          </div>
        </section>
      </main>
    </ToolShell>
  );
}
