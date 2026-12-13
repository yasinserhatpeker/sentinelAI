/** First-run rules (spec first-run-onboarding): where a person lands and when setup leads. */

/** An own project with no connected service: setup comes first. The demo never needs setup. */
export function needsSetup(workspace: { is_demo: boolean; service_count: number } | null | undefined): boolean {
  return Boolean(workspace) && !workspace!.is_demo && workspace!.service_count === 0;
}

/** The page a sign-in, `/app` or a project switch opens when no deep link was asked for. */
export function landingPath(workspace: { is_demo: boolean; service_count: number } | null | undefined): string {
  return needsSetup(workspace) ? "/kurulum" : "/genel-durum";
}

/** Session flags: set by the setup page and the demo card, read once by the tour. */
export const CONNECTED_FLAG = "sentinel-first-connection";
export const DEMO_TOUR_FLAG = "sentinel-demo-tour";

interface FlagStorage { getItem(key: string): string | null; setItem(key: string, value: string): void; removeItem(key: string): void }

export function setFlag(storage: FlagStorage | null | undefined, key: string): void {
  try { storage?.setItem(key, "1"); } catch { /* Private mode: the tour can still be started by hand. */ }
}

/** Reads and clears a flag, so it acts once. */
export function takeFlag(storage: FlagStorage | null | undefined, key: string): boolean {
  try {
    if (storage?.getItem(key) !== "1") return false;
    storage.removeItem(key);
    return true;
  } catch {
    return false;
  }
}
