import { defineCopy, intlLocale } from "../i18n";
import type { IncidentSummary } from "./types";

/**
 * How long an incident has lasted and whether it is still deviating (spec dashboard-at-a-glance,
 * items 3 and 25). Built only from started_at, last_seen_at and resolved_at; last_seen_at moves
 * forward with every deviation that joins the incident.
 */

/** An open incident with no new deviation for this long reads as calm. */
export const CALM_AFTER_MS = 5 * 60_000;

export type IncidentTiming = Pick<IncidentSummary, "status" | "started_at" | "last_seen_at" | "resolved_at">;

export interface IncidentClock {
  kind: "ongoing" | "calm" | "resolved";
  /** Whole minutes from start to now, or to the end for a resolved incident; at least 1. */
  minutes: number;
  /** Whole minutes since the last deviation; 0 means within the last minute. */
  lastMinutes: number;
}

export function incidentClock(incident: IncidentTiming, now: number): IncidentClock {
  const start = Date.parse(incident.started_at);
  const last = Date.parse(incident.last_seen_at);
  const resolved = incident.status === "resolved";
  const end = resolved ? Date.parse(incident.resolved_at ?? incident.last_seen_at) : now;
  const minutes = Math.max(1, Math.round((end - start) / 60_000));
  const lastMinutes = Math.max(0, Math.floor((now - last) / 60_000));
  const kind = resolved ? "resolved" : now - last > CALM_AFTER_MS ? "calm" : "ongoing";
  return { kind, minutes, lastMinutes };
}

const copy = defineCopy({
  tr: {
    min: (value: number) => `${value} dk`,
    hour: (hours: number, minutes: number) => (minutes ? `${hours} sa ${minutes} dk` : `${hours} sa`),
    day: (days: number, hours: number) => (hours ? `${days} gün ${hours} sa` : `${days} gün`),
    justNow: "az önce",
    ago: (amount: string) => `${amount} önce`,
    ongoing: (duration: string, last: string) => `${duration} sürüyor · son sapma ${last}`,
    calm: (last: string, duration: string) => `Sakinledi · son sapma ${last} · toplam ${duration}`,
    resolved: (duration: string) => `${duration} sürdü`,
    rowOngoing: "sürüyor",
    rowCalm: "sakinledi",
  },
  en: {
    min: (value: number) => `${value} min`,
    hour: (hours: number, minutes: number) => (minutes ? `${hours} h ${minutes} min` : `${hours} h`),
    day: (days: number, hours: number) => (hours ? `${days} d ${hours} h` : `${days} d`),
    justNow: "just now",
    ago: (amount: string) => `${amount} ago`,
    ongoing: (duration: string, last: string) => `Ongoing for ${duration} · last deviation ${last}`,
    calm: (last: string, duration: string) => `Calm · last deviation ${last} · ${duration} in total`,
    resolved: (duration: string) => `Lasted ${duration}`,
    rowOngoing: "ongoing",
    rowCalm: "calm",
  },
});

/** "42 dk", "1 sa 5 dk", "2 gün 3 sa". */
export function formatMinutes(minutes: number): string {
  const whole = Math.max(0, Math.round(minutes));
  if (whole < 60) return copy().min(whole);
  if (whole < 24 * 60) return copy().hour(Math.floor(whole / 60), whole % 60);
  return copy().day(Math.floor(whole / (24 * 60)), Math.floor((whole % (24 * 60)) / 60));
}

/** "az önce", "12 dk önce", "3 sa önce"; older than a day reads as a date. */
export function relativeWhen(iso: string, now: number): string {
  const at = Date.parse(iso);
  const minutes = Math.floor((now - at) / 60_000);
  if (minutes < 1) return copy().justNow;
  if (minutes < 60) return copy().ago(copy().min(minutes));
  if (minutes < 24 * 60) return copy().ago(copy().hour(Math.floor(minutes / 60), 0));
  return new Date(at).toLocaleString(intlLocale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function lastText(lastMinutes: number): string {
  return lastMinutes < 1 ? copy().justNow : copy().ago(formatMinutes(lastMinutes));
}

/** The incident header line: still deviating, calm, or how long it lasted. */
export function clockText(clock: IncidentClock): string {
  const duration = formatMinutes(clock.minutes);
  if (clock.kind === "resolved") return copy().resolved(duration);
  if (clock.kind === "calm") return copy().calm(lastText(clock.lastMinutes), duration);
  return copy().ongoing(duration, lastText(clock.lastMinutes));
}

/** The short duration in a list row: "18 dk" when resolved, otherwise "sürüyor" or "sakinledi". */
export function rowDuration(clock: IncidentClock): string {
  if (clock.kind === "resolved") return formatMinutes(clock.minutes);
  return clock.kind === "calm" ? copy().rowCalm : copy().rowOngoing;
}
