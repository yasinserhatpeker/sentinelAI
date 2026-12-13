import { ref, type Ref } from "vue";

/* One moment shared by every chart of a group (spec service-page-insights, AC4): pointing at or
   focusing a point on one chart shows the same minute on the others. Leaving clears it. */
const groups = new Map<string, Ref<number | null>>();

export function useSharedCursor(group: string | undefined): Ref<number | null> {
  if (!group) return ref<number | null>(null);
  let cursor = groups.get(group);
  if (!cursor) {
    cursor = ref<number | null>(null);
    groups.set(group, cursor);
  }
  return cursor;
}
