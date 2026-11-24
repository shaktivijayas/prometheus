// Forge data: the live local server (`prometheus serve`) when it answers, otherwise exported files.

export interface ForgePlan {
  roles: string[];
  model: Record<string, "small" | "large">;
  rounds: number;
  debate: boolean;
  temp: Record<string, number>;
}

export interface ForgeRecord {
  id: string;
  created: string;
  text: string;
  status: "queued" | "running" | "done" | "failed";
  plan: ForgePlan | null;
  prediction: { pred_mean?: number | null; pred_std?: number | null; reason?: string; version?: number } | null;
  parts: { runs_ok?: boolean; passed?: number; total?: number; open_issues?: number; seconds?: number };
  score: number | null;
  rating: number | null;
  creator_version: string | null;
  out_dir: string | null;
  error: string | null;
}

export interface ForgeEvent {
  round: number | string;
  role: string;
  kind: string;
  content: string;
  files?: string[];
  passed?: number;
  total?: number;
  runs?: boolean;
  run_detail?: string;
  issues?: number;
}

export interface ForgeBoard {
  task: string;
  plan_text: string;
  files: Record<string, string>;
  owners: Record<string, string>;
  tests: { passed: number; failed: number; errors: number; total: number; output: string } | null;
  issues: { id: number; author: string; file: string; text: string }[];
  log: ForgeEvent[];
}

export interface TaskDetail {
  record: ForgeRecord;
  board: ForgeBoard | null;
  events: ForgeEvent[];
}

export interface CreatorInfo {
  version: number;
  n_experiences: number;
  history: { task: string; predicted: number | null; actual: number | null; rating: number | null; version: string | null; plan?: ForgePlan }[];
}

export interface Practice {
  created: string;
  arms: Record<string, { mean: number; std: number; n: number }>;
  seeds: number[];
  tasks: Record<string, Record<string, number | null>>;
}

export interface Health {
  ok: boolean;
  ollama: string;
  queue: number;
  running?: string | null;
}

export interface ForgeSource {
  live: boolean;
  health: Health | null;
  listTasks(): Promise<ForgeRecord[]>;
  getTask(id: string): Promise<TaskDetail | null>;
  submit(text: string): Promise<{ id: string; position: number }>;
  rate(id: string, rating: 1 | -1): Promise<ForgeRecord>;
  creator(): Promise<CreatorInfo | null>;
  practice(): Promise<Practice | null>;
}

function base(): string {
  const b = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? "/";
  return b.endsWith("/") ? b : b + "/";
}

async function getJson<T>(f: typeof fetch, url: string): Promise<T | null> {
  try {
    const res = await f(url);
    if (!res.ok || !(res.headers.get("content-type") ?? "").includes("json")) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

async function postJson<T>(f: typeof fetch, url: string, body: unknown): Promise<T> {
  const res = await f(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error ?? `HTTP ${res.status}`);
  return data as T;
}

export async function forgeSource(f: typeof fetch = fetch): Promise<ForgeSource> {
  const root = base();
  const health = await getJson<Health>(f, `${root}api/health`);
  if (health?.ok) {
    const api = `${root}api/forge`;
    return {
      live: true,
      health,
      listTasks: async () => (await getJson<ForgeRecord[]>(f, `${api}/tasks`)) ?? [],
      getTask: (id) => getJson<TaskDetail>(f, `${api}/tasks/${encodeURIComponent(id)}`),
      submit: (text) => postJson(f, api, { text }),
      rate: (id, rating) => postJson(f, `${api}/tasks/${encodeURIComponent(id)}/rate`, { rating }),
      creator: () => getJson<CreatorInfo>(f, `${api}/creator`),
      practice: () => getJson<Practice>(f, `${api}/practice`),
    };
  }
  const data = `${root}data/forge`;
  const offline = () => Promise.reject(new Error("Forge runs on your own machine: start it with `prometheus serve`."));
  return {
    live: false,
    health: null,
    listTasks: async () => (await getJson<ForgeRecord[]>(f, `${data}/tasks.json`)) ?? [],
    getTask: (id) => getJson<TaskDetail>(f, `${data}/tasks/${encodeURIComponent(id)}.json`),
    submit: offline,
    rate: offline,
    creator: () => getJson<CreatorInfo>(f, `${data}/creator.json`),
    practice: () => getJson<Practice>(f, `${data}/practice.json`),
  };
}

export function groupByRound(events: ForgeEvent[]): { round: number | string; events: ForgeEvent[] }[] {
  const groups: { round: number | string; events: ForgeEvent[] }[] = [];
  for (const e of events) {
    const g = groups.find((x) => x.round === e.round);
    if (g) g.events.push(e);
    else groups.push({ round: e.round, events: [e] });
  }
  return groups;
}

export function roundLabel(round: number | string): string {
  if (round === 0) return "Plan and build";
  if (round === "final") return "Final pass";
  return `Review round ${round}`;
}
