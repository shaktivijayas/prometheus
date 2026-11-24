import { describe, expect, it } from "vitest";
import { forgeSource, groupByRound, type ForgeEvent } from "./forge";
import { parse } from "./router";

const ev = (round: number | string, kind: string, role = "x"): ForgeEvent => ({ round, kind, role, content: "" });

function fakeFetch(routes: Record<string, unknown>) {
  return async (url: string) => {
    const key = Object.keys(routes).find((k) => url.endsWith(k));
    if (!key) return new Response("not found", { status: 404, headers: { "content-type": "text/plain" } });
    return new Response(JSON.stringify(routes[key]), { status: 200, headers: { "content-type": "application/json" } });
  };
}

describe("forge", () => {
  it("groups events by round in the order they happened", () => {
    const groups = groupByRound([ev(0, "plan"), ev(0, "write"), ev(0, "tests"), ev(1, "review"), ev(1, "fix"), ev("final", "final"), ev("final", "review")]);
    expect(groups.map((g) => g.round)).toEqual([0, 1, "final"]);
    expect(groups[0].events.map((e) => e.kind)).toEqual(["plan", "write", "tests"]);
    expect(groups[2].events).toHaveLength(2);
  });

  it("uses the live API when the local server answers", async () => {
    const src = await forgeSource(fakeFetch({ "/api/health": { ok: true, ollama: "ok", queue: 0 }, "/api/forge/tasks": [{ id: "T0001" }] }) as typeof fetch);
    expect(src.live).toBe(true);
    expect((await src.listTasks())[0].id).toBe("T0001");
  });

  it("falls back to exported data when there is no local server", async () => {
    const src = await forgeSource(fakeFetch({ "data/forge/creator.json": { version: 3, n_experiences: 5, history: [] } }) as typeof fetch);
    expect(src.live).toBe(false);
    expect(await src.listTasks()).toEqual([]);
    expect((await src.creator())?.version).toBe(3);
    expect(await src.practice()).toBeNull();
    await expect(src.submit("x")).rejects.toThrow();
  });

  it("routes forge pages and survives malformed hashes", () => {
    expect(parse("#/forge")).toEqual({ page: "forge" });
    expect(parse("#/forge/T0003")).toEqual({ page: "forgeTask", id: "T0003" });
    expect(parse("#/runs/%E0")).toEqual({ page: "overview" });
  });
});
