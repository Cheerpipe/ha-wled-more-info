import { describe, expect, it } from "vitest";
import { formatPercent } from "../src/ha/entity";

describe("formatPercent", () => {
  it.each([
    ["en", "50%"],
    ["es", "50%"],
    ["he", "50%"],
    ["de", "50\u00A0%"],
    ["fr", "50\u00A0%"],
  ])("writes it like Home Assistant in %s", (language, expected) => {
    expect(formatPercent({ language }, 50.2)).toBe(expected);
  });
});
