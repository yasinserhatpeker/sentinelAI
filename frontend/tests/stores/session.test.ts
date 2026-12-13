import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";


const login = vi.fn();
const logout = vi.fn();
const refresh = vi.fn();
vi.mock("../../src/api/auth", () => ({
  initialiseCsrf: () => Promise.resolve(),
  login: (...args: unknown[]) => login(...args),
  logout: (...args: unknown[]) => logout(...args),
  refresh: (...args: unknown[]) => refresh(...args),
}));

const { useSessionStore } = await import("../../src/stores/session");

const session = { access: "access", user: { username: "operator", role: "operator" as const } };

describe("session auth transition", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    login.mockReset();
    logout.mockReset();
    refresh.mockReset();
  });

  it("keeps signing-in after success until a dashboard page is reached", async () => {
    login.mockResolvedValue(session);
    const store = useSessionStore();
    const pending = store.signIn("operator", "secret");
    expect(store.transition).toBe("signing-in");
    await pending;
    store.settleTransition(false);
    expect(store.transition).toBe("signing-in");
    store.settleTransition(true);
    expect(store.transition).toBeNull();
  });

  it("ends signing-in at once when the sign-in fails", async () => {
    login.mockRejectedValue(new Error("denied"));
    const store = useSessionStore();
    await expect(store.signIn("operator", "wrong")).rejects.toThrow("denied");
    expect(store.transition).toBeNull();
    expect(store.isAuthenticated).toBe(false);
  });

  it("keeps signing-out until a public page is reached", async () => {
    login.mockResolvedValue(session);
    logout.mockResolvedValue(undefined);
    const store = useSessionStore();
    await store.signIn("operator", "secret");
    store.settleTransition(true);
    await store.signOut();
    expect(store.transition).toBe("signing-out");
    store.settleTransition(true);
    expect(store.transition).toBe("signing-out");
    store.settleTransition(false);
    expect(store.transition).toBeNull();
  });

  it("shows restoring only without a session and ends it on any page", () => {
    const store = useSessionStore();
    store.beginRestore();
    expect(store.transition).toBe("restoring");
    store.settleTransition(false);
    expect(store.transition).toBeNull();
  });

  it("does not show restoring when a session is already in memory", async () => {
    login.mockResolvedValue(session);
    const store = useSessionStore();
    await store.signIn("operator", "secret");
    store.settleTransition(true);
    store.beginRestore();
    expect(store.transition).toBeNull();
  });
});
