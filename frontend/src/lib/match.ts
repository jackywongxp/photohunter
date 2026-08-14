import type { PhotoOut } from "../api/types";

export function canContinue(
  personCount: number,
  anySelected: boolean,
  faceCount: number,
): boolean {
  if (personCount === 0 && faceCount === 0) {
    return true;
  }
  if (personCount > 0 && !anySelected) {
    return false;
  }
  return true;
}

export function footerLine(counts: Record<string, number>): string {
  const copy = counts.copy ?? 0;
  const archive = counts.archive ?? 0;
  const bad = counts.bad ?? 0;
  const skip = counts.skip ?? 0;
  return `${copy} Photos will be Copied. ${archive} moved to Archive. ${bad} moved to Bad. ${skip} skipped.`;
}

export function photoHasSelectedPerson(photo: PhotoOut): boolean {
  return photo.faces.some((f) => f.selected_person);
}
