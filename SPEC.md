# Photohunter — Technical Spec (v2)

## Overview

A local web app that scans a folder of photos, automatically detects and groups all faces by person, lets the user select which person(s) they want (e.g., Alex, Jordan), then copies matched photos to a destination folder and archives the rest for review.

## Key Difference from v1

v1 required upfront reference photos. v2 is **discovery-first**: the app scans everything, clusters faces into person groups, and the user picks from the detected people. No reference photos needed beforehand — the app figures out who's in the photos for you.

## Workflow (User Journey)

### Step 1: Select Source Folder
- User clicks "Select Folder" → native folder picker (or path input)
- App scans the folder recursively for supported image files (.jpg, .jpeg, .png, .heic, .webp)
- Shows file count and total size

### Step 2: Scan & Detect Faces
- App processes each photo:
  - Detects all faces in the image
  - Extracts face embeddings (128-dim vectors) for each face
  - Stores face crop thumbnails (just the face, 150x150px)
- Progress bar shows: "Scanning photo 47/150..."
- On completion → proceeds to clustering

### Step 3: Cluster Faces into People
- App clusters all face embeddings by similarity using agglomerative clustering
- Faces of the same person group together (same person across different photos = one cluster)
- Each cluster = one detected "person"
- Clusters with only 1 face (might be noise) are grouped under "Unknown"
- Result: N person groups, each with a representative face thumbnail and photo count

### Step 4: Select Person(s) — Left Panel
- **Left sidebar** shows all detected person clusters:
  - Representative face thumbnail (largest/most frontal face in cluster)
  - Name label (auto-generated: "Person 1", "Person 2"...) — user can rename
  - Photo count ("appears in 23 photos")
  - Checkbox / click to select
- User selects one or more persons (e.g., clicks "Person 3" → renames to "Alex", clicks "Person 5" → renames to "Jordan")
- Multiple selection supported — photos matching ANY selected person are included

### Step 5: Review Matched Photos — Main Panel
- **Main panel** updates live as user selects/deselects persons
- Shows grid of all photos containing at least one selected person
- Each photo thumbnail shows:
  - Bounding box overlays (green = selected person, gray = other detected faces)
  - Filename
  - Which selected person(s) appear in this photo (small avatar badges)
  - Click → full-size view with all face boxes highlighted
- User can:
  - Deselect individual photos (exclude from copy even if matched) — right-click → "Exclude"
  - Switch back to left panel to add/remove persons
  - See live count: "87 photos matched"

### Step 6: Choose Destination & Confirm
- User clicks "Continue / Done" button
- Dialog appears:
  - "Copy matched photos to:" → folder picker (or browse to destination)
  - "Archive non-matched photos to:" → auto-suggested as `<source>/_archive/` (editable)
  - Summary: "87 photos will be copied to /destination/ | 63 photos will be archived to /source/_archive/"
  - Options:
    - [ ] Move non-matched (instead of copy) — checkbox, default unchecked
    - [ ] Keep original photos in place — checkbox, default checked (copy not move for matched)
- User clicks "Confirm"

### Step 7: Execute
- App copies matched photos to destination folder
- App moves (or copies) non-matched photos to archive folder
- Progress bar shows copy/move progress
- On completion → summary screen:
  - "✅ 87 photos copied to /destination/"
  - "📦 63 photos archived to /source/_archive/"
  - "View destination folder" button
  - "View archive folder" button
  - "Start over with new folder" button
- Full operation log saved to `archive_log.json` for undo

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                      Web Browser (localhost:5000)             │
│  ┌───────────────┐  ┌──────────────────────────────────────┐ │
│  │  Left Panel    │  │  Main Panel                           │ │
│  │  (People)      │  │  (Matched Photos Grid)                │ │
│  │                │  │                                        │ │
│  │ ┌──┐ Person 1 │  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐  │ │
│  │ │  │ 12 photos│  │  │IMG1│ │IMG2│ │IMG3│ │IMG4│ │IMG5│  │ │
│  │ └──┘ ☐       │  │  └────┘ └────┘ └────┘ └────┘ └────┘  │ │
│  │ ┌──┐ Person 2 │  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐  │ │
│  │ │  │ 23 photos│  │  │IMG6│ │IMG7│ │IMG8│ │IMG9│ │IMG10│ │ │
│  │ └──┘ ☑ Alex  │  │  └────┘ └────┘ └────┘ └────┘ └────┘  │ │
│  │ ┌──┐ Person 3 │  │                                        │ │
│  │ │  │ 8 photos │  │  87 photos matched                     │ │
│  │ └──┘ ☑ Jordan│  │                                        │ │
│  │ ┌──┐ Unknown  │  │                                        │ │
│  │ │  │ 3 photos │  │                                        │ │
│  │ └──┘ ☐       │  │                                        │ │
│  └───────────────┘  └──────────────────────────────────────┘ │
│  ┌──────────────────────────────────────────────────────────┐│
│  │ [Continue / Done]   87 selected                           ││
│  └──────────────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Face Detection & Encoding | `face_recognition` (dlib) | CPU-friendly, 99.38% LFW accuracy, simple API |
| Face Clustering | `scikit-learn` agglomerative clustering | Groups similar face embeddings into person clusters |
| Backend | Python + Flask | Lightweight, serves API + static files |
| Frontend | HTML/CSS/JS (vanilla) | No build step, simple enough |
| Image handling | Pillow + pillow-heif | Thumbnails, HEIC support |
| Storage | Local filesystem | 100% local, privacy-first |

### Why Clustering Instead of Reference Matching?

v1 required the user to provide reference photos of Alex before scanning. v2 flips this:
- **v1**: "Here's Alex's face → find photos matching it" (reference-based)
- **v2**: "Scan everything → show me who's in these photos → I'll pick Alex" (discovery-based)

v2 is better because:
- No need to prepare reference photos in advance
- User can see ALL people detected and pick multiple (Alex + Jordan in one pass)
- User might not have a good single reference photo — the app finds the best face in each cluster automatically
- More natural workflow — like Google Photos or Apple Photos "People" album

## Face Clustering Details

### Algorithm
1. Extract all face embeddings from all photos (128-dim vectors per face)
2. Normalize embeddings (L2 norm)
3. Agglomerative clustering with cosine distance:
   - Distance threshold: 0.4 (lower = more clusters/split, higher = fewer clusters/merge)
   - Faces within threshold distance → same person
   - Faces beyond threshold → different person
4. Sort clusters by size (most photos first)
5. Pick representative face per cluster (highest face detection confidence, most frontal)

### Parameters

| Parameter | Default | Range | Notes |
|-----------|---------|-------|-------|
| `clustering_threshold` | 0.4 | 0.3-0.5 | Lower = more strict (splits similar people). Higher = more lenient (merges similar people). For group photos with similar-looking people, 0.38 recommended |
| `min_cluster_size` | 2 | 1-5 | Clusters with fewer faces → "Unknown" bucket. Reduces noise from false detections |
| `face_detect_model` | "small" | "small"/"large" | "small" = faster (HOG-based). "large" = CNN, more accurate but 10x slower |
| `face_detect_upsample` | 1 | 0-2 | Upsample image before detection. 2 = finds smaller/distant faces but slower |
| `num_jitters` | 1 | 1-3 | Re-samples for encoding stability |
| `tolerance` | 0.55 | 0.4-0.7 | Used in Step 5 to confirm a face belongs to selected person (lower = stricter) |

### Recommended Settings for Group Photos

```python
CLUSTERING_THRESHOLD = 0.38  # similar-looking people, slightly stricter
MIN_CLUSTER_SIZE = 2          # single-face clusters → Unknown (reduces noise)
FACE_DETECT_MODEL = "small"   # batch processing, speed matters
FACE_DETECT_UPSAMPLE = 1      # default; bump to 2 if missing distant faces
NUM_JITTERS = 2               # more stable encoding for clustering
TOLERANCE = 0.55              # confirmation match threshold
```

## UI Design — Detailed

### Step 1: Folder Selection Screen
```
┌──────────────────────────────────────────────────────┐
│                                                      │
│              📸 Alex Photo Finder                    │
│                                                      │
│         Select a folder of photos to start           │
│                                                      │
│    ┌────────────────────────────────────────┐        │
│    │  /home/user/photos/event-photos-2026/         │  Browse│
│    └────────────────────────────────────────┘        │
│                                                      │
│                   [ Start Scanning ]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
```

### Step 2: Scanning Progress
```
┌──────────────────────────────────────────────────────┐
│  Scanning photos...                          [Cancel]│
│                                                      │
│  ████████████████████████░░░░░░░░  127/150           │
│                                                      │
│  Detecting faces in: IMG_0127.jpg                    │
│  Faces found so far: 342                             │
│  Photos processed: 127                               │
│                                                      │
│  ⏱ Estimated time remaining: ~30 seconds            │
└──────────────────────────────────────────────────────┘
```

### Step 3-5: Main Interface (People Selection + Photo Review)
```
┌────────────────┬─────────────────────────────────────┐
│  PEOPLE (5)    │  MATCHED PHOTOS (87)                 │
│                │                                      │
│ ┌──┐ ┌──┐     │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐    │
│ │👤│ │👤│     │  │     │ │     │ │     │ │     │    │
│ │  │ │  │     │  │IMG01│ │IMG02│ │IMG03│ │IMG04│    │
│ └──┘ └──┘     │  │  ✅ │ │  ✅ │ │  ✅ │ │  ✅ │    │
│ Person 1       │  └─────┘ └─────┘ └─────┘ └─────┘    │
│ 12 photos      │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐    │
│ ☐              │  │     │ │     │ │     │ │     │    │
│                │  │IMG05│ │IMG06│ │IMG07│ │IMG08│    │
│ ┌──┐ ┌──┐     │  │  ✅ │ │  ✅ │ │  ✅ │ │  ✅ │    │
│ │👤│ │👤│     │  └─────┘ └─────┘ └─────┘ └─────┘    │
│ │  │ │  │     │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐    │
│ └──┘ └──┘     │  │     │ │     │ │     │ │     │    │
│ Alex   Jordan │  │IMG09│ │IMG10│ │IMG11│ │IMG12│    │
│ 23 ph   18 ph │  │  ✅ │ │  ✅ │ │  ✅ │ │  ✅ │    │
│ ☑       ☑     │  └─────┘ └─────┘ └─────┘ └─────┘    │
│                │                                      │
│ ┌──┐ ┌──┐     │  Showing 87 of 150 photos            │
│ │👤│ │👤│     │  [All] [Matched] [Excluded]           │
│ │  │ │  │     │                                      │
│ └──┘ └──┘     │                                      │
│ Person 4       │                                      │
│ 8 photos       │                                      │
│ ☐              │                                      │
│                │                                      │
│ ┌──┐          │                                      │
│ │❓│          │                                      │
│ │  │          │                                      │
│ └──┘          │                                      │
│ Unknown        │                                      │
│ 3 photos       │                                      │
│ ☐              │                                      │
├────────────────┴─────────────────────────────────────┤
│  87 photos selected    [Continue / Done]             │
└──────────────────────────────────────────────────────┘
```

### Step 6: Destination & Confirm Dialog
```
┌──────────────────────────────────────────────────────┐
│  Confirm Operation                                   │
├──────────────────────────────────────────────────────┤
│                                                      │
│  Copy 87 matched photos to:                         │
│  ┌──────────────────────────────────────┐ [Browse]  │
│  │ /home/user/photos/selected-photos-2026/   │           │
│  └──────────────────────────────────────┘           │
│                                                      │
│  Archive 63 non-matched photos to:                  │
│  ┌──────────────────────────────────────┐ [Browse]  │
│  │ /home/user/photos/event-photos-2026/_archive│           │
│  └──────────────────────────────────────┘           │
│                                                      │
│  ☑ Copy matched (keep originals in place)           │
│  ☐ Move non-matched to archive (delete from source) │
│                                                      │
│  Summary:                                           │
│    ✅ 87 photos → /selected-photos-2026/ (copied)         │
│    📦 63 photos → /event-photos-2026/_archive/ (moved)      │
│                                                      │
│         [Cancel]     [Confirm & Execute]             │
└──────────────────────────────────────────────────────┘
```

### Step 7: Completion Screen
```
┌──────────────────────────────────────────────────────┐
│                    ✅ Done!                           │
├──────────────────────────────────────────────────────┤
│                                                      │
│  ✅ 87 photos copied to:                             │
│     /home/user/photos/selected-photos-2026/               │
│     [Open Folder]                                    │
│                                                      │
│  📦 63 photos archived to:                          │
│     /home/user/photos/event-photos-2026/_archive/            │
│     [Open Folder]                                    │
│                                                      │
│  Operation log saved: archive_log.json               │
│  [Undo last operation]                               │
│                                                      │
│  [Start over with new folder]                        │
└──────────────────────────────────────────────────────┘
```

### Photo Detail View (click any photo in main panel)
```
┌──────────────────────────────────────────────────────┐
│  IMG_0047.jpg                              [← Back]  │
├──────────────────────────────────────────────────────┤
│                                                      │
│    ┌────────────────────────────────────────┐        │
│    │                                        │        │
│    │     ┌─────┐                            │        │
│    │     │ 🟢  │  ← Alex (98% match)       │        │
│    │     └─────┘                            │        │
│    │              ┌─────┐                  │        │
│    │              │ ⚪  │  ← Person 4      │        │
│    │              └─────┘                  │        │
│    │                                        │        │
│    └────────────────────────────────────────┘        │
│                                                      │
│  Detected: 2 faces                                   │
│  - Face 1: Alex (0.32 distance) ✅                  │
│  - Face 2: Person 4 (not selected)                  │
│                                                      │
│  [Include in copy]  [Exclude from copy]              │
└──────────────────────────────────────────────────────┘
```

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Main app page |
| `/api/scan` | POST | Start scanning folder (body: `{folder: "/path"}`) |
| `/api/scan/status` | GET (SSE) | Live scan progress stream |
| `/api/clusters` | GET | Get all face clusters (person groups) |
| `/api/clusters/<id>` | PATCH | Rename a cluster (body: `{name: "Alex"}`) |
| `/api/photos` | GET | Get all photos, optionally filtered by selected clusters |
| `/api/photos/<filename>` | GET | Get single photo detail with face boxes |
| `/api/photos/<filename>/exclude` | POST | Exclude a photo from copy despite matching |
| `/api/photos/<filename>/include` | POST | Re-include an excluded photo |
| `/api/execute` | POST | Execute copy + archive (body: `{dest: "...", archive: "...", move_archive: false}`) |
| `/api/execute/status` | GET (SSE) | Live copy/move progress stream |
| `/api/undo` | POST | Undo last execute operation |
| `/api/folder/browse` | POST | Browse folders (body: `{path: "..."}`) returns subdirectories |
| `/thumbnail/<filename>` | GET | Serve photo thumbnail |
| `/facecrop/<cluster_id>/<face_id>` | GET | Serve face crop thumbnail for cluster |

## Data Model

### scan_results.json
```json
{
  "scan_date": "2026-08-13T14:30:00",
  "source_folder": "/home/user/photos/event-photos-2026/",
  "total_photos": 150,
  "total_faces": 342,
  "clusters": [
    {
      "cluster_id": 0,
      "name": "Alex",
      "face_count": 23,
      "photo_count": 23,
      "representative_face": "facecrop/0/12.jpg",
      "selected": true,
      "faces": [
        {"face_id": 5, "photo": "IMG_001.jpg", "distance": 0.28},
        {"face_id": 12, "photo": "IMG_003.jpg", "distance": 0.31}
      ]
    },
    {
      "cluster_id": 1,
      "name": "Jordan",
      "face_count": 18,
      "photo_count": 18,
      "representative_face": "facecrop/1/7.jpg",
      "selected": true,
      "faces": [...]
    },
    {
      "cluster_id": 2,
      "name": "Person 3",
      "face_count": 12,
      "photo_count": 12,
      "representative_face": "facecrop/2/3.jpg",
      "selected": false,
      "faces": [...]
    },
    {
      "cluster_id": -1,
      "name": "Unknown",
      "face_count": 3,
      "photo_count": 3,
      "representative_face": "facecrop/-1/0.jpg",
      "selected": false,
      "faces": [...]
    }
  ],
  "photos": [
    {
      "filename": "IMG_001.jpg",
      "path": "/home/user/photos/event-photos-2026/IMG_001.jpg",
      "faces": [
        {"face_id": 5, "cluster_id": 0, "box": {"top": 100, "right": 200, "bottom": 250, "left": 50}, "distance": 0.28},
        {"face_id": 6, "cluster_id": 2, "box": {"top": 110, "right": 310, "bottom": 260, "left": 160}, "distance": 0.45}
      ],
      "matched": true,
      "matched_clusters": [0],
      "excluded": false
    }
  ]
}
```

### archive_log.json
```json
{
  "timestamp": "2026-08-13T15:00:00",
  "source": "/home/user/photos/event-photos-2026/",
  "destination": "/home/user/photos/selected-photos-2026/",
  "archive": "/home/user/photos/event-photos-2026/_archive/",
  "operations": {
    "copied": [
      {"filename": "IMG_001.jpg", "from": "...", "to": "..."},
      {"filename": "IMG_003.jpg", "from": "...", "to": "..."}
    ],
    "archived": [
      {"filename": "IMG_002.jpg", "from": "...", "to": "..."},
      {"filename": "IMG_005.jpg", "from": "...", "to": "..."}
    ]
  }
}
```

## Configuration

```python
# config.py
# Face detection
FACE_DETECT_MODEL = "small"        # "small" (HOG, fast) or "large" (CNN, accurate)
FACE_DETECT_UPSAMPLE = 1           # 0-2, higher finds smaller faces
NUM_JITTERS = 2                     # re-samples for encoding stability

# Clustering
CLUSTERING_THRESHOLD = 0.38        # cosine distance, lower = more clusters
MIN_CLUSTER_SIZE = 2               # clusters smaller → "Unknown" bucket
TOLERANCE = 0.55                    # confirmation match threshold

# Image processing
MAX_IMAGE_SIZE = 1920              # downscale large images before processing
THUMBNAIL_WIDTH = 300              # gallery thumbnail width
FACE_CROP_SIZE = 150               # face crop thumbnail size

# File handling
SUPPORTED_FORMATS = [".jpg", ".jpeg", ".png", ".heic", ".webp"]
COPY_NOT_MOVE = True               # copy matched (keep originals), move non-matched to archive
```

## File Structure

```
photohunter/
├── app.py                 # Flask app (main entry point)
├── config.py              # Configuration
├── scanner.py             # Face detection + encoding
├── clusterer.py           # Face clustering logic
├── executor.py            # Copy/archive operations + undo
├── requirements.txt
├── README.md
├── static/
│   ├── style.css
│   └── app.js
├── templates/
│   └── index.html
├── data/                   # auto-generated at runtime
│   ├── scan_results.json
│   ├── archive_log.json
│   ├── thumbnails/          # photo thumbnails
│   └── facecrops/           # face crop thumbnails
│       ├── 0/               # cluster 0 face crops
│       ├── 1/               # cluster 1 face crops
│       └── -1/              # Unknown bucket
└── README.md
```

## Dependencies

```
flask>=3.0
face-recognition>=1.3
scikit-learn>=1.3
Pillow>=10.0
pillow-heif>=0.12
numpy>=1.24
```

### System Requirements

- **OS**: Linux (Ubuntu/Debian) or macOS
- **Python**: 3.10+
- **RAM**: 4GB minimum (8GB recommended — clustering holds all embeddings in memory)
- **CPU**: Any modern CPU (no GPU required)
- **Disk**: ~500MB for app data (thumbnails + face crops) + space for copied photos
- **dlib**: requires cmake + C++ compiler for installation

## Performance Estimates

| Phase | 150 photos | 500 photos | Notes |
|-------|-----------|-----------|-------|
| Face detection + encoding | ~5-8 min | ~15-25 min | Dominant cost, ~2-3s/photo on CPU |
| Clustering | ~2-5 sec | ~10-20 sec | Fast, operates on embeddings only |
| Thumbnail + face crop generation | ~30-60 sec | ~2-3 min | I/O bound |
| Copy + archive execution | ~10-30 sec | ~1-3 min | Depends on file sizes |

## Edge Cases & Mitigations

| Edge Case | Mitigation |
|-----------|------------|
| **Two people look very similar** (Alex + similar-aged friend) | Clustering may merge them into one cluster. User can lower threshold via advanced settings, or split cluster manually (future enhancement). Tolerance for confirmation step helps distinguish. |
| **Same person looks different across photos** (hat, sunglasses, angle) | May split into two clusters. User selects both clusters and renames to same person. |
| **No face detected** (scenery, back of head, blurred) | Photo won't appear in any cluster. Shows in "non-matched" archive for manual review. |
| **HEIC format** (iPhone photos) | Convert to JPG via pillow-heif before processing |
| **Very large photos** (4032×3024) | Downscale to 1920px max before face detection |
| **Duplicate photos** | Hash-based dedup; only process unique images, map duplicates to same result |
| **Group photos with many faces** | All faces detected and clustered. User sees all person clusters and picks the ones they want. |
| **Blurry or low-res faces** | May not be detected or may cluster into "Unknown". These photos end up in archive for manual review. |
| **Undo after execute** | archive_log.json records all copy/move operations; undo reverses them |
| **Same person in only 1 photo** | Goes to "Unknown" bucket (min_cluster_size=2). User can still select Unknown to include those. |

## Privacy & Safety

- **100% local**: No internet connection required, no cloud APIs called
- **No photos leave the machine**: All processing on-device
- **Personal photos**: All processing stays on your machine; nothing is uploaded
- **Non-destructive**: Matched photos are copied (not moved) by default; originals stay in place
- **Undo supported**: Last operation can be reversed
- **Face embeddings stored locally**: In scan_results.json, deleted when app is closed (or kept for re-scan)

## Limitations

1. **Clustering accuracy on similar-looking people**: face_recognition models work best on frontal adult faces. Similar-looking people in group photos may over-merge (two people in one cluster) or over-split (one person with different accessories in different clusters). User can adjust threshold and manually select multiple clusters for the same person.
2. **Memory usage**: All face embeddings are held in memory for clustering. ~342 faces × 128 dims × 8 bytes ≈ 350KB — negligible. But image loading during scan uses memory. For 1000+ photos, process in batches.
3. **Side profiles**: The "small" model detects frontal and near-frontal faces best. Profiles > 45° may be missed.
4. **No persistent session**: If app is closed mid-review, scan_results.json preserves the scan but UI selection state (which clusters selected, which photos excluded) is lost. Consider auto-saving selections to a session file.
5. **Folder picker**: Browser-based folder pickers are limited. May fall back to manual path input with a "Browse" API endpoint for server-side directory listing.

## Future Enhancements (Optional)

1. **Manual cluster split/merge**: If two people are in one cluster, user can drag faces into separate groups. If one person is in two clusters, user can merge them.
2. **Re-scan with adjusted threshold**: Change clustering threshold without re-detecting faces (reuses cached embeddings).
3. **Multi-folder mode**: Scan multiple folders at once (e.g., vacation + reunion + birthday).
4. **Date grouping**: Use EXIF dates to group photos by day, show timeline.
5. **Export gallery**: Generate a static HTML gallery of matched photos to share with family.
6. **Keyboard shortcuts**: J/K navigate photos, 1-9 select clusters, Space to exclude/include, Enter to confirm.
7. **Dark mode**: For late-night sorting.
8. **Confidence indicator per cluster**: Show average intra-cluster distance to indicate clustering quality.