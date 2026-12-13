/* Typed clients and plain-language helpers for the service page insights (spec service-page-insights).
   `releases.v1`: the last 10 releases of one service with a 30-minute before/after comparison.
   `checks.v1`: one row per signal the service sends, with detection's verdict and a copy count. */

import { defineCopy, formatPercent, intlLocale } from "../i18n";
import { getInsight } from "./service";

export type ReleaseVerdict = "steady" | "worse" | "better" | "not_enough_data" | "too_recent";
export type ReleaseMeasure = "latency" | "errors" | "traffic";
export interface ReleaseSide { p95_ms: number | null; error_rate: number | null; requests_per_min: number | null; minutes: number }
export interface Release {
  id: string; deployed_at: string; deployment_id: string; commit: string; description: string;
  before: ReleaseSide; after: ReleaseSide; verdict: ReleaseVerdict; changed: ReleaseMeasure[]; minutes_until_ready: number | null;
}
export interface ReleasesResponse { schema_version: "releases.v1"; results: Release[] }

export type CheckSignal = "latency" | "errors" | "cpu" | "memory" | "queue" | "database" | "tasks";
export interface Check { signal: CheckSignal; value: number; usual: number | null; unit: string; flagged: boolean; flagged_minutes: number; flagged_value: number | null }
export interface ChecksResponse { schema_version: "checks.v1"; instance_count: number | null; unattributed_minutes: number; results: Check[] }

export function getReleases(token: string, scope: { environment: string; service: string }) {
  return getInsight<ReleasesResponse>("releases", token, scope);
}
export function getChecks(token: string, scope: { environment: string; service: string; start: string; end: string }) {
  return getInsight<ChecksResponse>("checks", token, scope);
}

const copy = defineCopy({
  tr: {
    steady: "Belirgin bir değişiklik yok.",
    notEnough: "Karşılaştırma için yeterli veri yok.",
    tooRecent: (minutes: number) => `Karşılaştırma ${minutes} dakika sonra hazır olur.`,
    worse: { latency: (ratio: string) => `Yanıt süresi yayından sonra ${ratio} katına çıktı.`, errors: (from: string, to: string) => `Hatalı istekler yayından sonra ${from} oranından ${to} oranına çıktı.`, traffic: (ratio: string) => `Gelen istekler yayından sonra ${ratio} katına düştü.` },
    better: { latency: (ratio: string) => `Yanıt süresi yayından sonra ${ratio} katına indi.`, errors: (from: string, to: string) => `Hatalı istekler yayından sonra ${from} oranından ${to} oranına indi.`, traffic: (ratio: string) => `Gelen istekler yayından sonra ${ratio} katına çıktı.` },
    check: {
      latency: (value: string, usual: string | null) => `Yanıt süresi ${value}${usual ? `, normalde ${usual}` : ""}.`,
      errors: (value: string, usual: string | null) => `Hatalı istek oranı ${value}${usual ? `, normalde ${usual}` : ""}.`,
      cpu: (value: string, usual: string | null) => `İşlemci kullanımı ${value}${usual ? `, normalde ${usual}` : ""}.`,
      memory: (value: string, usual: string | null) => `Bellek ${value}${usual ? `, normalde ${usual}` : ""}.`,
      queue: (value: string, usual: string | null) => `Kuyrukta en çok ${value} iş bekledi${usual ? `, normalde ${usual}` : ""}.`,
      database: (value: string, usual: string | null) => `Veritabanı sorguları ${value} sürdü${usual ? `, normalde ${usual}` : ""}.`,
      tasks: (value: string, usual: string | null) => `${value} görev hatayla bitti${usual ? `, normalde ${usual}` : ""}.`,
    },
    differed: (minutes: number) => `Bu aralıkta ${minutes} dakika her zamankinden farklıydı.`,
    differedValue: (minutes: number) => `Bu değer, farklı geçen ${minutes} dakikaya ait.`,
    names: { latency: "Yanıt süresi", errors: "Hatalı istekler", cpu: "İşlemci", memory: "Bellek", queue: "Kuyruk", database: "Veritabanı", tasks: "Görevler" },
  },
  en: {
    steady: "No notable change.",
    notEnough: "Not enough data to compare.",
    tooRecent: (minutes: number) => `The comparison is ready in ${minutes} minutes.`,
    worse: { latency: (ratio: string) => `Response time rose to ${ratio} times its earlier level after the release.`, errors: (from: string, to: string) => `Failed requests rose from ${from} to ${to} after the release.`, traffic: (ratio: string) => `Incoming requests fell to ${ratio} times their earlier level after the release.` },
    better: { latency: (ratio: string) => `Response time fell to ${ratio} times its earlier level after the release.`, errors: (from: string, to: string) => `Failed requests fell from ${from} to ${to} after the release.`, traffic: (ratio: string) => `Incoming requests rose to ${ratio} times their earlier level after the release.` },
    check: {
      latency: (value: string, usual: string | null) => `Response time ${value}${usual ? `, usually ${usual}` : ""}.`,
      errors: (value: string, usual: string | null) => `Failed request rate ${value}${usual ? `, usually ${usual}` : ""}.`,
      cpu: (value: string, usual: string | null) => `CPU use ${value}${usual ? `, usually ${usual}` : ""}.`,
      memory: (value: string, usual: string | null) => `Memory ${value}${usual ? `, usually ${usual}` : ""}.`,
      queue: (value: string, usual: string | null) => `Up to ${value} jobs waited in the queue${usual ? `, usually ${usual}` : ""}.`,
      database: (value: string, usual: string | null) => `Database queries took ${value}${usual ? `, usually ${usual}` : ""}.`,
      tasks: (value: string, usual: string | null) => `${value} tasks ended with an error${usual ? `, usually ${usual}` : ""}.`,
    },
    differed: (minutes: number) => `It differed from usual for ${minutes} minutes in this range.`,
    differedValue: (minutes: number) => `This value covers the ${minutes} minutes that differed.`,
    names: { latency: "Response time", errors: "Failed requests", cpu: "CPU", memory: "Memory", queue: "Queue", database: "Database", tasks: "Tasks" },
  },
});

const ratio = (value: number) => value.toLocaleString(intlLocale(), { maximumFractionDigits: 1 });
const whole = (value: number) => Math.round(value).toLocaleString(intlLocale());

/** One sentence for a release row, from the measure that moved most (latency, then errors, then traffic). */
export function releaseSentence(release: Release): string {
  const t = copy();
  if (release.verdict === "too_recent") return t.tooRecent(release.minutes_until_ready ?? 30);
  if (release.verdict === "not_enough_data") return t.notEnough;
  if (release.verdict === "steady" || !release.changed.length) return t.steady;
  const words = release.verdict === "worse" ? t.worse : t.better;
  const { before, after } = release;
  const measure = release.changed[0]!;
  if (measure === "latency" && before.p95_ms && after.p95_ms !== null) return words.latency(ratio(after.p95_ms / before.p95_ms));
  if (measure === "errors" && before.error_rate !== null && after.error_rate !== null) return words.errors(formatPercent(before.error_rate * 100), formatPercent(after.error_rate * 100));
  if (measure === "traffic" && before.requests_per_min && after.requests_per_min !== null) return words.traffic(ratio(after.requests_per_min / before.requests_per_min));
  return t.steady;
}

export function formatCheckValue(check: Pick<Check, "signal" | "unit">, value: number): string {
  if (check.unit === "ms") return `${whole(value)} ms`;
  if (check.unit === "ratio") return formatPercent(value * 100);
  if (check.unit === "percent") return formatPercent(value);
  if (check.unit === "mb") return `${whole(value)} MB`;
  return whole(value);
}

export function checkSentence(check: Check): string {
  const usual = check.usual === null ? null : formatCheckValue(check, check.usual);
  // A flagged row shows the value of the minutes that differed: the whole window's median can match the usual value.
  if (check.flagged && check.flagged_minutes && check.flagged_value !== null) {
    return `${copy().check[check.signal](formatCheckValue(check, check.flagged_value), usual)} ${copy().differedValue(check.flagged_minutes)}`;
  }
  const base = copy().check[check.signal](formatCheckValue(check, check.value), usual);
  return check.flagged && check.flagged_minutes ? `${base} ${copy().differed(check.flagged_minutes)}` : base;
}

export const checkName = (signal: CheckSignal) => copy().names[signal];
