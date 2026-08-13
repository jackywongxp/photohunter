import { create } from "zustand";
import type { JobReview, JobSummary } from "../api/types";

type JobStore = {
  jobId: string | null;
  job: JobSummary | null;
  review: JobReview | null;
  setJob: (job: JobSummary) => void;
  setReview: (review: JobReview) => void;
  clear: () => void;
};

export const useJobStore = create<JobStore>((set) => ({
  jobId: null,
  job: null,
  review: null,
  setJob: (job) => set({ jobId: job.id, job }),
  setReview: (review) => set({ review, job: review.job, jobId: review.job.id }),
  clear: () => set({ jobId: null, job: null, review: null }),
}));
