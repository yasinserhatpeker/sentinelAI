import type { TimeRange } from "../stores/scope";
import { bucketFor } from "./range";
import type { SeriesBucket } from "./types";

/* The service page window, as the address carries it (spec service-page-insights, AC5):
   `?aralik=1h|6h|24h` for a preset, or `?baslangic=…&bitis=…` (ISO, whole minutes) for a window
   picked by dragging on a chart. Bad or out-of-bounds values fall back quietly. */

export const MAX_WINDOW_MS = 24 * 60 * 60 * 1000;
export const MIN_WINDOW_MS = 2 * 60 * 1000;
const OLDEST_MS = 7 * 24 * 60 * 60 * 1000;

/** A release drawn on a chart: when it went out and its version label. */
export interface ReleaseMark { time: number; label: string }
export interface CustomWindow { start: number; end: number }
export interface ServiceWindow { range: TimeRange; custom: CustomWindow | null }

export const isRange = (value: unknown): value is TimeRange => value === "1h" || value === "6h" || value === "24h";
const floorMinute = (time: number) => Math.floor(time / 60_000) * 60_000;

/** The window the address asks for, or `fallback` with no custom window. */
export function parseServiceWindow(query: Record<string, unknown>, fallback: TimeRange, now = Date.now()): ServiceWindow {
  const range = isRange(query.aralik) ? query.aralik : fallback;
  const custom = parseCustom(query.baslangic, query.bitis, now);
  return { range, custom };
}

function parseCustom(rawStart: unknown, rawEnd: unknown, now: number): CustomWindow | null {
  if (typeof rawStart !== "string" || typeof rawEnd !== "string") return null;
  const start = Date.parse(rawStart);
  const end = Date.parse(rawEnd);
  if (!Number.isFinite(start) || !Number.isFinite(end)) return null;
  if (end - start < MIN_WINDOW_MS || end - start > MAX_WINDOW_MS) return null;
  if (start < now - OLDEST_MS || end > now + 60_000) return null;
  return { start: floorMinute(start), end: floorMinute(end) };
}

/** A bucket that keeps a custom window detailed and under the series point limit (500). */
export function bucketForSpan(spanMs: number): SeriesBucket {
  if (spanMs <= 2 * 60 * 60 * 1000) return "1m";
  if (spanMs <= 8 * 60 * 60 * 1000) return "5m";
  return "15m";
}

export function windowBucket(window: ServiceWindow): SeriesBucket {
  return window.custom ? bucketForSpan(window.custom.end - window.custom.start) : bucketFor[window.range];
}

/** Address query for a window; other keys of `current` (like `karar`) are kept. */
export function windowQuery(current: Record<string, unknown>, window: ServiceWindow): Record<string, string> {
  const kept = Object.fromEntries(Object.entries(current).filter(([key, value]) => !["aralik", "baslangic", "bitis"].includes(key) && typeof value === "string")) as Record<string, string>;
  if (window.custom) return { ...kept, aralik: window.range, baslangic: new Date(window.custom.start).toISOString(), bitis: new Date(window.custom.end).toISOString() };
  return { ...kept, aralik: window.range };
}

/** Turns a drag across the chart (two times) into a custom window, or null if it is too short. */
export function dragWindow(from: number, to: number): CustomWindow | null {
  const start = floorMinute(Math.min(from, to));
  const end = floorMinute(Math.max(from, to));
  if (end - start < MIN_WINDOW_MS) return null;
  return { start, end: Math.min(end, start + MAX_WINDOW_MS) };
}
