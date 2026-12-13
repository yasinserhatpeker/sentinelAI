import { describe, expect, it } from "vitest";

import { useSharedCursor } from "../../src/composables/shared-cursor";

// Spec service-page-insights, AC4.
describe("shared cursor", () => {
  it("gives every chart of a group the same moment and keeps groups apart", () => {
    const first = useSharedCursor("service-page-test");
    const second = useSharedCursor("service-page-test");
    const other = useSharedCursor("another-group");
    first.value = 123;
    expect(second.value).toBe(123);
    expect(other.value).toBeNull();
    second.value = null;
    expect(first.value).toBeNull();
  });

  it("a chart outside any group keeps its own cursor", () => {
    const own = useSharedCursor(undefined);
    own.value = 5;
    expect(useSharedCursor(undefined).value).toBeNull();
  });
});
