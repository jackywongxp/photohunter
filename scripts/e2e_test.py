#!/usr/bin/env python3
"""End-to-end API test for Photohunter Job flow."""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000/api/v1"
SOURCE = Path("/tmp/photohunter-e2e/source")
DEST = Path("/tmp/photohunter-e2e/destination")


def request(method: str, path: str, body: dict | None = None) -> dict:
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body).encode()
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read().decode()
        return json.loads(raw) if raw else {}


def wait_for_scan(job_id: str, timeout: float = 300) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = request("GET", f"/jobs/{job_id}")
        status = job.get("status")
        print(f"  scan status: {status} ({job.get('photos_scanned', 0)}/{job.get('photos_total', 0)})")
        if status == "scanned":
            return job
        if status == "created" and job.get("scan_message") == "Scan cancelled.":
            raise RuntimeError("Scan was cancelled")
        time.sleep(1)
    raise TimeoutError(f"Scan did not finish within {timeout}s")


def main() -> int:
    print("=== Photohunter E2E Test ===\n")

    # 1. Validate source
    print("1. Validate source path")
    valid = request("POST", "/jobs/validate-path", {"source_path": str(SOURCE)})
    assert valid["valid"], f"Invalid source: {valid.get('error')}"
    print(f"   OK: {SOURCE} ({len(list(SOURCE.glob('*')))} files)\n")

    # 2. Create or resume job
    print("2. Create job")
    job = request("POST", "/jobs", {"source_path": str(SOURCE)})
    job_id = job["id"]
    if job.get("status") == "scanned":
        print(f"   Resuming scanned Job: {job_id}\n")
    else:
        print(f"   Job ID: {job_id}\n")
        print("3. Start scan")
        request("POST", f"/jobs/{job_id}/scan")
        job = wait_for_scan(job_id)
        print(f"   Scanned: {job['photos_scanned']} photos, skipped: {job.get('photos_skipped', 0)}\n")

    # 4. Review
    print("4. Get review")
    review = request("GET", f"/jobs/{job_id}/review")
    persons = review["persons"]
    match_photos = review["match_photos"]
    print(f"   Persons: {len(persons)}, Match photos: {len(match_photos)}")
    for p in persons:
        print(f"     - {p['name']}: {p['photo_count']} photos, selected={p['selected']}")

    assert persons, "Expected at least one Person after scan"
    target = persons[0]
    print(f"   Selecting: {target['name']}\n")

    # 5. Select person
    print("5. Select person and rename")
    review = request(
        "PATCH",
        f"/jobs/{job_id}/persons/{target['id']}",
        {"selected": True, "name": "TestPerson"},
    )
    matches = review["match_photos"]
    print(f"   Matches: {len(matches)}\n")
    assert matches, "Expected at least one Match after selecting a Person"

    # 6. Execute
    print("6. Execute (copy matches, archive unmatched)")
    DEST.mkdir(parents=True, exist_ok=True)
    if any(DEST.iterdir()):
        for child in DEST.iterdir():
            if child.is_file():
                child.unlink()
    result = request("POST", f"/jobs/{job_id}/execute", {"destination_path": str(DEST)})
    print(f"   Copied: {result['copied']}, Archived: {result['archived']}, Bad: {result['bad']}")
    assert result["copied"] >= 1, "Expected at least one copied Match"
    copied_files = list(DEST.iterdir())
    assert copied_files, "Destination folder should contain copied files"
    print(f"   Destination files: {[f.name for f in copied_files]}\n")

    # 7. Verify source still has matches
    print("7. Verify matches remain in Source")
    for m in matches:
        src_file = SOURCE / m["rel_path"]
        assert src_file.exists(), f"Match should remain in Source: {src_file}"
    print("   OK: matched photos still in Source\n")

    # 8. Undo
    print("8. Undo execute")
    undo = request("POST", f"/jobs/{job_id}/undo")
    print(f"   {undo['message']}")
    assert not list(DEST.iterdir()), "Destination should be empty after undo"
    print("   OK: destination cleared\n")

    print("=== E2E PASSED ===")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, TimeoutError, urllib.error.URLError) as exc:
        print(f"\n=== E2E FAILED ===\n{exc}", file=sys.stderr)
        raise SystemExit(1) from exc
