import { describe, expect, it } from "vitest";

import { setLocale, type Locale } from "../../src/i18n";
import { homeCopy } from "../../src/onboarding/home-copy";
import { markSeen, nextStep, previousStep, seenHere, shouldAutoStart, TOUR_STEP_COUNT, tourSteps, TOUR_STORAGE_KEY } from "../../src/onboarding/tour";
import { setupGuide } from "../../src/onboarding/setup-guide";

const memory = () => {
  const map = new Map<string, string>();
  return { getItem: (key: string) => map.get(key) ?? null, setItem: (key: string, value: string) => { map.set(key, value); }, map };
};

describe("tour steps", () => {
  it("walks the page parts in page order and ends on a closing card", () => {
    for (const language of ["tr", "en"] as Locale[]) {
      setLocale(language);
      expect(tourSteps().map((step) => step.target)).toEqual([
        "ov-status", "ov-figures", "ov-lines", "ov-map", "svc-charts", "svc-checks", "svc-releases", "svc-deps",
        "inc-list", "inc-steps", "notifications", "experiments", null,
      ]);
      expect(tourSteps().filter((step) => step.page)).toHaveLength(TOUR_STEP_COUNT);
      expect(TOUR_STEP_COUNT).toBe(12);
    }
    setLocale("tr");
  });

  it("has the same step ids in both languages", () => {
    setLocale("tr");
    const turkish = tourSteps().map((step) => step.id);
    setLocale("en");
    const english = tourSteps().map((step) => step.id);
    setLocale("tr");
    expect(english).toEqual(turkish);
  });

  it("skips the experiments step outside the demo project", () => {
    expect(tourSteps(false).map((step) => step.page)).not.toContain("experiments");
    expect(tourSteps(false)).toHaveLength(TOUR_STEP_COUNT);
  });

  it("moves forward and back within bounds and finishes after the last step", () => {
    const total = tourSteps().length;
    expect(nextStep(0, total)).toBe(1);
    expect(nextStep(total - 1, total)).toBeNull();
    expect(previousStep(0)).toBe(0);
    expect(previousStep(3)).toBe(2);
  });
});

describe("start rules", () => {
  const base = { seen: false, isDemo: false, hasServices: true, justConnected: true, page: "overview" };

  it("starts after the first connection, on the overview", () => {
    expect(shouldAutoStart(base)).toBe(true);
    expect(shouldAutoStart({ ...base, page: "home" })).toBe(true);
  });

  it("never starts twice, on an empty project or away from the overview", () => {
    expect(shouldAutoStart({ ...base, seen: true })).toBe(false);
    expect(shouldAutoStart({ ...base, hasServices: false })).toBe(false);
    expect(shouldAutoStart({ ...base, justConnected: false })).toBe(false);
    expect(shouldAutoStart({ ...base, page: "incidents" })).toBe(false);
    expect(shouldAutoStart({ ...base, page: "setup" })).toBe(false);
  });

  it("starts on a first visit to the demo project", () => {
    expect(shouldAutoStart({ ...base, isDemo: true, hasServices: false, justConnected: false })).toBe(true);
    expect(shouldAutoStart({ ...base, isDemo: true, seen: true })).toBe(false);
  });
});

describe("seen flag", () => {
  it("is kept per browser after finishing or skipping", () => {
    const storage = memory();
    expect(seenHere(storage)).toBe(false);
    markSeen(storage);
    expect(storage.map.get(TOUR_STORAGE_KEY)).toBe("1");
    expect(seenHere(storage)).toBe(true);
  });

  it("treats a broken storage as seen so the tour cannot loop", () => {
    const broken = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } };
    expect(seenHere(broken)).toBe(true);
    expect(() => markSeen(broken)).not.toThrow();
    expect(seenHere(null)).toBe(true);
  });
});

const guideTexts = () => {
  const guide = setupGuide();
  return [guide.demoTitle, guide.demoText, guide.testTitle, guide.testText, guide.testWaiting, guide.testOk, guide.testExpired, guide.checklistTitle, ...guide.checklist, guide.successText, guide.readOnly,
    ...Object.values(guide.choices).flatMap((item) => [item.label, item.who])];
};

describe.each(["tr", "en"] as Locale[])("home and tour copy (%s)", (language) => {
  const collect = () => {
    setLocale(language);
    const home = homeCopy();
    const steps = tourSteps();
    const all = [home.intro.say, home.intro.note, ...home.flow.flatMap((item) => [item.title, item.text]), ...home.screens.flatMap((item) => [item.title, item.shows, item.when]), ...home.terms.flatMap((item) => [item.term, item.text]), ...home.notes, ...steps.flatMap((step) => [step.title, step.text]), ...guideTexts()];
    const titles = [...home.flow.map((item) => item.title), ...home.screens.map((item) => item.title), ...steps.map((step) => step.title)];
    setLocale("tr");
    return { all, titles };
  };

  it("never says AI, yapay zeka or Isolation Forest", () => {
    for (const text of collect().all) {
      expect(text).not.toMatch(/\bAI\b/);
      expect(text).not.toMatch(/yapay\s+zek/i);
      expect(text).not.toMatch(/Isolation Forest/i);
      expect(text).not.toContain(";");
    }
  });

  it("uses no question-form headings", () => {
    for (const title of collect().titles) expect(title).not.toMatch(/\?/);
  });
});
