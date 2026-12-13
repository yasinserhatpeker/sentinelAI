import { defineStore } from "pinia";
import { computed, ref, watch } from "vue";

import { useWorkspaceStore } from "./workspace";

const store = () => (typeof window === "undefined" ? null : window.sessionStorage);

/** The setup step reached in this project, 1–3, for the menu mark (spec first-run-onboarding). */
export const useSetupProgressStore = defineStore("setup-progress", () => {
  const workspace = useWorkspaceStore();
  const key = computed(() => `sentinel-setup-step:${workspace.current?.slug ?? ""}`);
  const step = ref(1);
  watch(key, (value) => {
    let saved = 1;
    try { saved = Number(store()?.getItem(value)) || 1; } catch { saved = 1; }
    step.value = Math.min(Math.max(saved, 1), 3);
  }, { immediate: true });
  function set(value: number) {
    step.value = Math.min(Math.max(Math.round(value), 1), 3);
    try { store()?.setItem(key.value, String(step.value)); } catch { /* The mark simply restarts at 1. */ }
  }
  return { step, set };
});
