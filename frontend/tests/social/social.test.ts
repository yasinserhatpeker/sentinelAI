import { afterEach, describe, expect, it, vi } from "vitest";

import { socialProviders, startSocial } from "../../src/api/auth";
import { setLocale } from "../../src/i18n";
import { invitationRedirect } from "../../src/router/access";
import { socialMessage, socialMessages } from "../../src/social/labels";
import { getConnections, removeConnection, startConnection } from "../../src/social/service";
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

  it("lists, starts and removes the signed-in person's connections", async () => {
    const fetched = vi.fn(async (_path: string, options?: RequestInit) => options?.method === "DELETE"
      ? { ok: true, status: 204, json: async () => { throw new Error("no body"); } }
      : answer(options?.method === "POST" ? { redirect: "https://provider.example/" } : { results: [] }));
    vi.stubGlobal("fetch", fetched);
    expect((await getConnections("t")).results).toEqual([]);
    expect((await startConnection("t", "github")).redirect).toBe("https://provider.example/");
    await expect(removeConnection("t", "github")).resolves.toBeUndefined();
    expect(fetched.mock.calls.map(([path, options]) => [options?.method ?? "GET", path])).toEqual([
      ["GET", "/api/auth/v1/social/connections/"], ["POST", "/api/auth/v1/social/connections/github/"], ["DELETE", "/api/auth/v1/social/connections/github/"],
    ]);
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
