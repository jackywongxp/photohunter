import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { jobsApi } from "../api/jobs";
import PhotoThumb from "../components/PhotoThumb";
import ToolShell from "../components/ToolShell";
import { canContinue, footerLine } from "../lib/match";
import { useJobStore } from "../stores/jobStore";

export default function ReviewPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const { review, setReview } = useJobStore();
  const [gridMode, setGridMode] = useState<"matches" | "excluded">("matches");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!jobId) return;
    const data = await jobsApi.review(jobId);
    setReview(data);
  }, [jobId, setReview]);

  useEffect(() => {
    load().catch((e) => setError(e instanceof Error ? e.message : "Could not load review."));
  }, [load]);

  if (!review || !jobId) {
    return (
      <ToolShell>
        <main className="p-8 text-warm-muted">Loading…</main>
      </ToolShell>
    );
  }

  const persons = review.persons;
  const anySelected = persons.some((p) => p.selected);
  const faceCount = persons.length;
  const photos =
    gridMode === "matches" ? review.match_photos : review.excluded_photos;

  const continueEnabled = canContinue(persons.length, anySelected, faceCount);

  async function togglePerson(personId: string, selected: boolean) {
    try {
      const data = await jobsApi.updatePerson(jobId, personId, { selected: !selected });
      setReview(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed.");
    }
  }

  async function renamePerson(personId: string, name: string) {
    try {
      const data = await jobsApi.updatePerson(jobId, personId, { name });
      setReview(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Rename failed.");
    }
  }

  async function excludePhoto(photoId: string) {
    try {
      const data = await jobsApi.toggleExclude(jobId, photoId);
      setReview(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Exclude failed.");
    }
  }

  const sourceName = review.job.source_path.split("/").pop() ?? review.job.source_path;

  return (
    <ToolShell>
      <div className="flex min-h-screen flex-col">
        <header className="tool-header flex items-center gap-4 px-6 py-3 text-sm">
          <strong className="text-warm-brown">Photohunter</strong>
          <span className="text-warm-muted truncate">{sourceName}</span>
          <span className="text-warm-muted">{review.job.photos_scanned} Photos</span>
        </header>

        <div className="flex flex-1 min-h-0">
          <aside className="w-60 shrink-0 border-r border-warm-secondary-border p-4 overflow-auto">
            <h2 className="text-xs font-bold uppercase tracking-wide text-warm-muted mb-4">
              People ({persons.length})
            </h2>
            <ul className="flex flex-col gap-3">
              {persons.map((person) => (
                <li
                  key={person.id}
                  className={`flex items-center gap-3 p-2 rounded-lg ${
                    person.selected ? "bg-warm-surface border border-warm-input-border" : ""
                  }`}
                >
                  {person.face_crop_url && (
                    <img
                      src={person.face_crop_url}
                      alt=""
                      className="w-12 h-12 rounded-full object-cover border border-warm-secondary-border"
                    />
                  )}
                  <div className="flex-1 min-w-0">
                    <input
                      className="warm-input text-sm py-1 px-2"
                      value={person.name}
                      onBlur={(e) => {
                        if (e.target.value.trim() !== person.name) {
                          renamePerson(person.id, e.target.value.trim());
                        }
                      }}
                      onChange={(e) => {
                        const next = review.persons.map((p) =>
                          p.id === person.id ? { ...p, name: e.target.value } : p,
                        );
                        setReview({ ...review, persons: next });
                      }}
                    />
                    <p className="text-xs text-warm-muted">{person.photo_count} Photos</p>
                  </div>
                  <input
                    type="checkbox"
                    checked={person.selected}
                    onChange={() => togglePerson(person.id, person.selected)}
                    aria-label={`Select ${person.name}`}
                    className="w-5 h-5"
                  />
                </li>
              ))}
            </ul>
          </aside>

          <main className="flex-1 p-6 overflow-auto min-w-0">
            <div className="flex items-center gap-4 mb-4">
              <button
                type="button"
                className={`warm-btn text-sm ${gridMode === "matches" ? "warm-btn-secondary" : "warm-btn-ghost"}`}
                onClick={() => setGridMode("matches")}
              >
                Matches ({review.match_photos.length})
              </button>
              <button
                type="button"
                className={`warm-btn text-sm ${gridMode === "excluded" ? "warm-btn-secondary" : "warm-btn-ghost"}`}
                onClick={() => setGridMode("excluded")}
              >
                Excluded ({review.excluded_photos.length})
              </button>
            </div>

            {photos.length === 0 && (
              <p className="text-warm-muted">
                {gridMode === "matches"
                  ? "No Matches for the selected People."
                  : "No Excluded Photos yet."}
              </p>
            )}

            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {photos.map((photo) => (
                <PhotoThumb
                  key={photo.id}
                  photo={photo}
                  jobId={jobId}
                  onToggleExclude={() => excludePhoto(photo.id)}
                />
              ))}
            </div>
            {error && <p className="mt-4 text-sm text-warm-coral">{error}</p>}
          </main>
        </div>

        <footer className="tool-header flex items-center justify-between px-6 py-4 gap-4">
          <p className="text-sm text-warm-body">{footerLine(review.counts)}</p>
          <button
            type="button"
            className="warm-btn warm-btn-primary"
            disabled={!continueEnabled}
            onClick={() => navigate(`/job/${jobId}/confirm`)}
          >
            Continue
          </button>
        </footer>
      </div>
    </ToolShell>
  );
}
