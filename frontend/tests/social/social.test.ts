import { afterEach, describe, expect, it, vi } from "vitest";

import { socialProviders, startSocial } from "../../src/api/auth";
import { setLocale } from "../../src/i18n";
import { invitationRedirect } from "../../src/router/access";
import { socialMessage, socialMessages } from "../../src/social/labels";
import { pendingInvitation, takePendingInvitation } from "../../src/workspace/invitation";

afterEach(() => { setLocale("tr"); vi.unstubAllGlobals(); });

const answer = (body: unknown, status = 200) => ({ ok: status < 400, status, json: async () => body });

describe("Google and GitHub messages", () => {
  it("explains every refusal in plain words in both languages, with a fallback", () => {
    for (const locale of ["tr", "en"] as const) {
      setLocale(locale);
      const codes = Object.keys(socialMessages());
      expect(codes).toContain("social_link_required");
      for (const code of codes) expect(socialMessage(code)).not.toMatch(/social_|oauth|token|;/i);
      expect(socialMessage("something_new")).toBe(socialMessages().other);
    }
  });
});

describe("Google and GitHub requests", () => {
  it("lists providers and starts with the requested page and invitation in the body", async () => {
    const fetched = vi.fn(async (path: string, _options?: RequestInit) => {
      if (path === "/api/auth/csrf/") return answer({ csrfToken: "csrf" });
      return answer(path.endsWith("/start/") ? { redirect: "https://provider.example/" } : { providers: ["github"] });
    });
    vi.stubGlobal("fetch", fetched);
    vi.stubGlobal("document", { cookie: "" });
    expect(await socialProviders()).toEqual(["github"]);
    expect(await startSocial("google", { next: "/olaylar", invitation: "sntinv_a" })).toBe("https://provider.example/");
    const [path, options] = fetched.mock.calls.at(-1)!;
    expect(path).toBe("/api/auth/v1/social/google/start/");
    expect(JSON.parse(String(options?.body))).toEqual({ next: "/olaylar", invitation: "sntinv_a" });
    expect((options?.headers as Record<string, string>)["X-CSRFToken"]).toBe("csrf");
  });
});

describe("an invitation after a refused sign-in", () => {
  it("returns to memory from the sign-in address and leaves the address", () => {
    const query = { social_error: "social_provider_error", next: "/katil" };
    expect(invitationRedirect({ name: "login", hash: "#sntinv_back", query })).toEqual({ name: "login", query, replace: true });
    expect(pendingInvitation()).toBe("sntinv_back");
    expect(takePendingInvitation()).toBe("sntinv_back");
    expect(invitationRedirect({ name: "login", hash: "#other", query: {} })).toBeNull();
    expect(pendingInvitation()).toBe("");
  });
});
