import { defineStore } from "pinia";
import { ref, watch } from "vue";

import { readReducedMotion, writeReducedMotion } from "../onboarding/greeting";

export type ChartLayout = "rows" | "combined";
const CHART_LAYOUT_KEY = "sentinel-overview-chart-layout";
const storage = () => (typeof window === "undefined" ? null : window.localStorage);

/** Browser-local dashboard preferences. "Hareketi azalt" sets `dash-still` on <html>. */
export const usePreferencesStore = defineStore("preferences", () => {
  const reducedMotion = ref(readReducedMotion(storage()));

  watch(reducedMotion, (on) => {
    writeReducedMotion(storage(), on);
    if (typeof document !== "undefined") document.documentElement.classList.toggle("dash-still", on);
  });
  if (typeof document !== "undefined") document.documentElement.classList.toggle("dash-still", reducedMotion.value);

  function toggleReducedMotion() { reducedMotion.value = !reducedMotion.value; }

  // Overview chart: one row per service (default) or every service in one chart.
  const chartLayout = ref<ChartLayout>(storage()?.getItem(CHART_LAYOUT_KEY) === "combined" ? "combined" : "rows");
  watch(chartLayout, (value) => { try { storage()?.setItem(CHART_LAYOUT_KEY, value); } catch { /* storage full or blocked */ } });

  return { reducedMotion, toggleReducedMotion, chartLayout };
});

/** True when the system or the dashboard setting asks for no motion. */
export function motionReduced(): boolean {
  if (typeof window === "undefined") return true;
  return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)
    || document.documentElement.classList.contains("dash-still");
}
