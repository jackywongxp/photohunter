import { describe, expect, it } from "vitest";
import { canContinue, footerLine } from "./match";

describe("match helpers", () => {
  it("disables Continue when Persons exist but none selected", () => {
    expect(canContinue(3, false, 10)).toBe(false);
  });

  it("allows Continue with zero Faces", () => {
    expect(canContinue(0, false, 0)).toBe(true);
  });

  it("formats footer counts", () => {
    expect(footerLine({ copy: 87, archive: 62, bad: 1, skip: 2 })).toBe(
      "87 Photos will be Copied. 62 moved to Archive. 1 moved to Bad. 2 skipped.",
    );
  });
});
