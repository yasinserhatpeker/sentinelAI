import { onBeforeUnmount, onMounted, ref } from "vue";

/**
 * A `now` that moves once a minute, for durations and "12 dk önce" texts (spec
 * dashboard-at-a-glance). It only re-renders; it never fetches. One interval per
 * component, cleared when the component leaves.
 */
export function useMinuteClock() {
  const now = ref(Date.now());
  let timer: ReturnType<typeof setInterval> | undefined;
  onMounted(() => {
    timer = setInterval(() => { now.value = Date.now(); }, 60_000);
  });
  onBeforeUnmount(() => clearInterval(timer));
  return now;
}
