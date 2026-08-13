export type JobSummary = {
  id: string;
  source_path: string;
  destination_path: string | null;
  status: string;
  photos_total: number;
  photos_scanned: number;
  photos_skipped: number;
  source_fingerprint: string | null;
  can_resume: boolean;
  execute_summary: string | null;
};

export type FaceBox = {
  id: string;
  person_id: string | null;
  person_name: string | null;
  x: number;
  y: number;
  w: number;
  h: number;
  selected_person: boolean;
};

export type PersonOut = {
  id: string;
  name: string;
  selected: boolean;
  photo_count: number;
  face_crop_url: string | null;
};

export type PhotoOut = {
  id: string;
  rel_path: string;
  excluded: boolean;
  thumb_url: string | null;
  faces: FaceBox[];
};

export type JobReview = {
  job: JobSummary;
  persons: PersonOut[];
  match_photos: PhotoOut[];
  excluded_photos: PhotoOut[];
  counts: Record<string, number>;
};

export type ExecuteResult = {
  copied: number;
  archived: number;
  bad: number;
  skipped: number;
  skipped_paths: string[];
  summary: string;
};

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : "Request failed.";
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}
