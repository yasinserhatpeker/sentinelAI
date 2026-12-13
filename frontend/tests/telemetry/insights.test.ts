import { afterEach, describe, expect, it } from "vitest";

import { setLocale } from "../../src/i18n";
import { checkSentence, releaseSentence, type Release } from "../../src/telemetry/insights";

// Spec service-page-insights, AC2, AC3, AC8 and AC9.
const side = (p95: number | null, errors: number | null, traffic: number | null) => ({ p95_ms: p95, error_rate: errors, requests_per_min: traffic, minutes: 30 });
const release = (patch: Partial<Release>): Release => ({
  id: "r", deployed_at: "2026-12-13T10:00:00Z", deployment_id: "v2", commit: "", description: "",
  before: side(100, 0.01, 60), after: side(100, 0.01, 60), verdict: "steady", changed: [], minutes_until_ready: null, ...patch,
});

afterEach(() => setLocale("tr"));

describe("release sentence", () => {
  it("names the measure that moved, in plain words", () => {
    setLocale("tr");
    expect(releaseSentence(release({}))).toBe("Belirgin bir değişiklik yok.");
    expect(releaseSentence(release({ verdict: "worse", changed: ["latency"], after: side(210, 0.01, 60) }))).toBe("Yanıt süresi yayından sonra 2,1 katına çıktı.");
    expect(releaseSentence(release({ verdict: "worse", changed: ["errors"], after: side(100, 0.04, 60) }))).toBe("Hatalı istekler yayından sonra %1 oranından %4 oranına çıktı.");
    expect(releaseSentence(release({ verdict: "too_recent", minutes_until_ready: 12 }))).toBe("Karşılaştırma 12 dakika sonra hazır olur.");
    expect(releaseSentence(release({ verdict: "not_enough_data" }))).toBe("Karşılaştırma için yeterli veri yok.");
  });

  it("has an English sentence for each case", () => {
    setLocale("en");
    expect(releaseSentence(release({ verdict: "better", changed: ["latency"], after: side(50, 0.01, 60) }))).toBe("Response time fell to 0.5 times its earlier level after the release.");
  });
});

describe("check sentence", () => {
  it("shows the window value next to the usual value in the right unit", () => {
    setLocale("tr");
    expect(checkSentence({ signal: "memory", value: 412.4, usual: 380, unit: "mb", flagged: true, flagged_minutes: 10, flagged_value: null })).toBe("Bellek 412 MB, normalde 380 MB. Bu aralıkta 10 dakika her zamankinden farklıydı.");
    expect(checkSentence({ signal: "latency", value: 57, usual: 57, unit: "ms", flagged: true, flagged_minutes: 45, flagged_value: 132 })).toBe("Yanıt süresi 132 ms, normalde 57 ms. Bu değer, farklı geçen 45 dakikaya ait.");
    expect(checkSentence({ signal: "errors", value: 0.025, usual: null, unit: "ratio", flagged: false, flagged_minutes: 0, flagged_value: null })).toBe("Hatalı istek oranı %2,5.");
    expect(checkSentence({ signal: "queue", value: 1240, usual: 90, unit: "count", flagged: false, flagged_minutes: 0, flagged_value: null })).toBe("Kuyrukta en çok 1.240 iş bekledi, normalde 90.");
  });
});
