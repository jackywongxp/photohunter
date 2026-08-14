import type {
  ExecuteResult,
  JobReview,
  JobSummary,
} from "./types";
import { apiFetch } from "./types";

export const jobsApi = {
  pickFolder: (prompt: string) =>
    apiFetch<{ path: string | null }>(
      `/api/v1/jobs/pick-folder?prompt=${encodeURIComponent(prompt)}`,
      { method: "POST" },
    ),

  validatePath: (path: string) =>
    apiFetch<{ path: string; valid: boolean; error: string | null }>(
      "/api/v1/jobs/validate-path",
      { method: "POST", body: JSON.stringify({ source_path: path }) },
    ),

  resumeCheck: (sourcePath: string) =>
    apiFetch<JobSummary | null>(
      `/api/v1/jobs/resume-check?source_path=${encodeURIComponent(sourcePath)}`,
    ),

  create: (sourcePath: string) =>
    apiFetch<JobSummary>("/api/v1/jobs", {
      method: "POST",
      body: JSON.stringify({ source_path: sourcePath }),
    }),

  get: (jobId: string) => apiFetch<JobSummary>(`/api/v1/jobs/${jobId}`),

  review: (jobId: string) => apiFetch<JobReview>(`/api/v1/jobs/${jobId}/review`),

  startScan: (jobId: string) =>
    apiFetch<{ status: string }>(`/api/v1/jobs/${jobId}/scan`, { method: "POST" }),

  cancelScan: (jobId: string) =>
    apiFetch<{ status: string }>(`/api/v1/jobs/${jobId}/scan/cancel`, { method: "POST" }),

  updatePerson: (jobId: string, personId: string, data: { name?: string; selected?: boolean }) =>
    apiFetch<JobReview>(`/api/v1/jobs/${jobId}/persons/${personId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  toggleExclude: (jobId: string, photoId: string) =>
    apiFetch<JobReview>(`/api/v1/jobs/${jobId}/photos/${photoId}/exclude`, {
      method: "POST",
    }),

  execute: (jobId: string, destinationPath: string) =>
    apiFetch<ExecuteResult>(`/api/v1/jobs/${jobId}/execute`, {
      method: "POST",
      body: JSON.stringify({ destination_path: destinationPath }),
    }),

  undo: (jobId: string) =>
    apiFetch<{ message: string }>(`/api/v1/jobs/${jobId}/undo`, { method: "POST" }),

  openPath: (jobId: string, path: string) =>
    apiFetch<{ ok: boolean }>(
      `/api/v1/jobs/${jobId}/open-path?path=${encodeURIComponent(path)}`,
      { method: "POST" },
    ),
};
