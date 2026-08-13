import { useState } from "react";
import type { FaceBox, PhotoOut } from "../api/types";

type PhotoThumbProps = {
  photo: PhotoOut;
  jobId: string;
  onToggleExclude: () => void;
};

export default function PhotoThumb({ photo, jobId, onToggleExclude }: PhotoThumbProps) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <div
        className={`relative rounded-lg overflow-hidden border ${
          photo.excluded ? "opacity-60 border-warm-coral" : "border-warm-secondary-border"
        }`}
      >
        <button
          type="button"
          className="absolute right-2 top-2 z-10 warm-btn warm-btn-ghost text-xs px-2 py-1 min-h-0"
          onClick={(e) => {
            e.stopPropagation();
            setOpen(true);
          }}
        >
          Open
        </button>
        <button
          type="button"
          className="block w-full aspect-[4/3] relative bg-warm-surface"
          onClick={onToggleExclude}
          aria-pressed={photo.excluded}
        >
          {photo.thumb_url && (
            <img src={photo.thumb_url} alt="" className="w-full h-full object-cover" />
          )}
          {photo.faces.map((face) => (
            <span
              key={face.id}
              className={`face-box ${face.selected_person ? "selected" : "other"}`}
              style={{
                left: `${face.x * 100}%`,
                top: `${face.y * 100}%`,
                width: `${face.w * 100}%`,
                height: `${face.h * 100}%`,
              }}
            />
          ))}
          {photo.excluded && (
            <span className="absolute bottom-2 left-2 rounded bg-white/90 px-2 py-0.5 text-xs font-bold text-warm-brown">
              Excluded · Bad
            </span>
          )}
        </button>
      </div>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-8"
          role="dialog"
          aria-modal="true"
        >
          <div className="warm-card max-w-4xl w-full p-4 flex flex-col gap-4">
            <div className="flex justify-between items-center">
              <p className="font-semibold text-warm-brown truncate">{photo.rel_path}</p>
              <button type="button" className="warm-btn warm-btn-ghost" onClick={() => setOpen(false)}>
                Close
              </button>
            </div>
            <div className="relative max-h-[70vh] overflow-auto">
              <img
                src={`/api/v1/jobs/${jobId}/photos/${photo.id}/full`}
                alt={photo.rel_path}
                className="max-w-full h-auto"
              />
              {photo.faces.map((face: FaceBox) => (
                <span
                  key={face.id}
                  className={`face-box ${face.selected_person ? "selected" : "other"}`}
                  style={{
                    left: `${face.x * 100}%`,
                    top: `${face.y * 100}%`,
                    width: `${face.w * 100}%`,
                    height: `${face.h * 100}%`,
                  }}
                />
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
