import { describe, it, expect, vi, afterEach } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { TierSidebar } from "../TierSidebar";
import { api, type CtfChallengeSummary } from "~/lib/api";

const ch = (id: number, tier: CtfChallengeSummary["tier"], solved = false): CtfChallengeSummary => ({
  id, tier, solved, title: `Level ${id}`, category: "misc", difficulty: "easy",
  points: 10, solves: 0, tags: [], hint_count: 0, file_count: 0,
});

describe("TierSidebar", () => {
  it("counts per tier, expands, and opens a challenge", () => {
    const onSelect = vi.fn();
    render(<TierSidebar challenges={[ch(1, "noob", true), ch(2, "noob"), ch(3, "script-kiddie")]} onSelect={onSelect} />);
    expect(screen.getByText("1/3 solved", { exact: false })).toBeDefined();
    expect(screen.queryByText("Level 1")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /^Noob/ }));
    fireEvent.click(screen.getByText("Level 2"));
    expect(onSelect).toHaveBeenCalledWith(2);
    expect(screen.getByRole("button", { name: /Guru/ })).toHaveProperty("disabled", true);
  });
});

describe("CTF service client", () => {
  afterEach(() => { vi.unstubAllGlobals(); localStorage.clear(); });

  const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

  function stubFetch(serviceStatuses: number[]) {
    let issued = 0;
    const calls: { url: string; auth?: string }[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url, auth: (init?.headers as Record<string, string>)?.Authorization });
      if (url.endsWith("/api/ctf-token")) return json(200, { token: `ctf-${++issued}`, expires_in: 300 });
      return json(serviceStatuses.shift() ?? 200, { events: [] });
    }));
    return calls;
  }

  it("sends no token when signed out", async () => {
    const calls = stubFetch([]);
    await api.getCtfEvents();
    expect(calls).toHaveLength(1);
    expect(calls[0].auth).toBeUndefined();
  });

  it("uses the service token, never the session token, and renews it on 401", async () => {
    localStorage.setItem("auth_token", "session-a");
    const calls = stubFetch([200, 401, 200]);
    await api.getCtfEvents();
    await api.getCtfEvents();
    const service = calls.filter((c) => !c.url.endsWith("/api/ctf-token"));
    expect(service.map((c) => c.auth)).toEqual(["Bearer ctf-1", "Bearer ctf-1", "Bearer ctf-2"]);
  });
});
