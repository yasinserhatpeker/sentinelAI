import { defineStore } from "pinia";
import { computed, ref } from "vue";

import { CONNECTED_FLAG, DEMO_TOUR_FLAG, takeFlag } from "../onboarding/first-run";
import { markSeen, nextStep, previousStep, seenHere, shouldAutoStart, tourSteps } from "../onboarding/tour";
import { usePeopleStore } from "./people";
import { useWorkspaceStore } from "./workspace";

const local = () => (typeof window === "undefined" ? null : window.localStorage);
const sessionFlags = () => (typeof window === "undefined" ? null : window.sessionStorage);

/** Shared tour state: the layout may start it once; the account menu and Başlarken replay it. */
export const useTourStore = defineStore("tour", () => {
  const index = ref<number | null>(null);
  const open = computed(() => index.value !== null);
  const workspace = useWorkspaceStore();
  const people = usePeopleStore();
  // Same rule as the sidebar: experiments are listed only for the demo project.
  const steps = computed(() => tourSteps(workspace.current?.is_demo ?? true));
  const total = computed(() => steps.value.length);
  /** Page steps only; the closing card carries no count. */
  const pageSteps = computed(() => steps.value.filter((item) => item.page).length);
  const step = computed(() => (index.value === null ? null : steps.value[index.value] ?? null));

  function start() { index.value = 0; }

  /** Called once the workspace and the profile have loaded. Returns whether it started. */
  function maybeStart(page: string | null | undefined): boolean {
    if (open.value) return false;
    const fromDemoCard = takeFlag(sessionFlags(), DEMO_TOUR_FLAG);
    if (fromDemoCard && workspace.current?.is_demo) { start(); return true; }
    const seenOnProfile = Boolean(people.profile?.tour_seen_at);
    const seenInBrowser = seenHere(local());
    // An older browser flag moves to the profile, so other browsers know too.
    if (seenInBrowser && !seenOnProfile) void people.markTourSeen();
    const justConnected = takeFlag(sessionFlags(), CONNECTED_FLAG);
    const go = shouldAutoStart({
      seen: seenOnProfile || seenInBrowser,
      isDemo: workspace.current?.is_demo ?? false,
      hasServices: (workspace.current?.service_count ?? 0) > 0,
      justConnected,
      page,
    });
    if (go) start();
    return go;
  }
  function finish() {
    index.value = null;
    markSeen(local());
    void people.markTourSeen();
  }
  function next() {
    if (index.value === null) return;
    const following = nextStep(index.value, total.value);
    if (following === null) finish();
    else index.value = following;
  }
  function back() { if (index.value !== null) index.value = previousStep(index.value); }

  return { index, open, step, steps, total, pageSteps, start, maybeStart, finish, next, back };
});
