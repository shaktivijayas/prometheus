import { useCallback, useEffect, useMemo, useState } from "react";
import { BarChart, Legend, LineChart } from "../components/Chart";
import { Block, Loading, Missing, PageHead } from "../components/UI";
import { forgeSource, groupByRound, roundLabel, type CreatorInfo, type ForgeEvent, type ForgePlan, type ForgeRecord, type ForgeSource, type Practice, type TaskDetail } from "../lib/forge";
import { href } from "../lib/router";
import { fmt } from "../lib/stats";

const ARM_LABEL: Record<string, { label: string; color: string }> = {
  creator: { label: "Trained Creator", color: "var(--arm-trained)" },
  default: { label: "Default team", color: "var(--arm-clone)" },
  random: { label: "Random team", color: "var(--arm-random)" },
};

const KIND_LABEL: Record<string, string> = {
  plan: "wrote the plan", debate: "debated the plan", write: "wrote files", tests: "ran the tests",
  review: "reviewed the work", fix: "fixed problems", final: "final pass",
};

function useSource(): ForgeSource | null {
  const [src, setSrc] = useState<ForgeSource | null>(null);
  useEffect(() => { forgeSource().then(setSrc); }, []);
  return src;
}

/** Re-run `load` every `ms` while `active` is true. */
function usePoll(load: () => void, active: boolean, ms: number) {
  useEffect(() => {
    if (!active) return;
    const id = window.setInterval(load, ms);
    return () => window.clearInterval(id);
  }, [load, active, ms]);
}

function teamText(plan: ForgePlan | null): string {
  if (!plan) return "-";
  return `${plan.roles.length} children · ${plan.rounds} review round${plan.rounds === 1 ? "" : "s"}${plan.debate ? " · debate" : ""}`;
}

function StatusPill({ status }: { status: ForgeRecord["status"] }) {
  return <span className={`pill ${status}`}>{status === "running" ? "building" : status}</span>;
}

// --------------------------------------------------------------- list page

export function ForgeView() {
  const src = useSource();
  const [tasks, setTasks] = useState<ForgeRecord[] | null>(null);
  const [creator, setCreator] = useState<CreatorInfo | null>(null);
  const [practice, setPractice] = useState<Practice | null>(null);

  const load = useCallback(() => {
    if (!src) return;
    src.listTasks().then(setTasks);
    src.creator().then(setCreator);
    src.practice().then(setPractice);
  }, [src]);
  useEffect(load, [load]);
  usePoll(load, !!src?.live && !!tasks?.some((t) => t.status === "queued" || t.status === "running"), 3000);

  return (
    <>
      <PageHead title="Forge"
        lede="Give it a task. The Creator picks a team of local coding models, they plan, build, test and review it together, and the Creator learns from how it went. Everything runs on this computer, for free." />
      {!src && <Loading height={120} />}
      {src && (src.live ? <NewTask src={src} onSubmitted={load} /> : (
        <Missing title="Forge runs on your own machine.">
          <p className="small">Start it with <code>prometheus serve</code>, then open <code>http://127.0.0.1:5190/#/forge</code>. This public page only shows the Creator's recorded learning.</p>
        </Missing>
      ))}

      {src && (src.live || (tasks && tasks.length > 0)) && (
        <Block title="Tasks" intro="Newest first. Open a task to see the team's whole conversation, the files and the tests.">
          {!tasks ? <Loading /> : tasks.length === 0 ? <p className="muted small">No tasks yet. Describe something above.</p> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Task</th><th>What</th><th>Status</th><th>Team</th><th className="num">Tests</th><th className="num">Score</th><th>Rating</th></tr></thead>
                <tbody>
                  {tasks.map((t) => (
                    <tr key={t.id}>
                      <td><a href={href.forgeTask(t.id)}>{t.id}</a></td>
                      <td className="what">{t.text}</td>
                      <td><StatusPill status={t.status} /></td>
                      <td className="small">{teamText(t.plan)}</td>
                      <td className="num">{t.parts?.total !== undefined ? `${t.parts.passed}/${t.parts.total}` : "-"}</td>
                      <td className="num">{fmt(t.score)}</td>
                      <td>{t.rating === 1 ? "👍" : t.rating === -1 ? "👎" : ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Block>
      )}

      {src && <Learning creator={creator} practice={practice} />}
    </>
  );
}

function NewTask({ src, onSubmitted }: { src: ForgeSource; onSubmitted: () => void }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const ollamaOk = src.health?.ollama === "ok";
  const submit = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const r = await src.submit(text.trim());
      setText("");
      setMsg(r.position > 0 ? `Queued as ${r.id}: ${r.position} task${r.position === 1 ? "" : "s"} ahead of it.` : `Started ${r.id}.`);
      onSubmitted();
    } catch (e) {
      setMsg(String((e as Error).message));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="panel new-task">
      <label htmlFor="forge-task"><h3>What should the team build?</h3></label>
      <textarea id="forge-task" rows={4} value={text} maxLength={20000} onChange={(e) => setText(e.target.value)}
        placeholder="e.g. A web page with a to-do list that remembers items in the browser" />
      <div className="new-task-row">
        <button className="btn primary" disabled={busy || !text.trim()} onClick={submit}>{busy ? "Sending…" : "Build it"}</button>
        <span className="small muted">Takes about 5 to 20 minutes on this laptop. Tasks run one at a time.</span>
      </div>
      {msg && <p className="small" role="status">{msg}</p>}
      {!ollamaOk && src.health && <p className="small warn-text" role="alert">Local models are not ready: {src.health.ollama}</p>}
    </div>
  );
}

function Learning({ creator, practice }: { creator: CreatorInfo | null; practice: Practice | null }) {
  const done = (creator?.history ?? []).filter((h) => h.actual !== null);
  const predicted = done.map((h, i) => ({ x: i + 1, y: h.predicted ?? NaN })).filter((p) => Number.isFinite(p.y));
  return (
    <Block title="Is the Creator learning?"
      intro="Every finished task (and every rating) retrains the Creator. A good Creator predicts its teams' scores well and, on the practice suite's hidden tests, beats the default and random teams.">
      <div className="grid-2">
        <div className="panel">
          <h3>Its prediction vs what happened</h3>
          {done.length === 0 ? <p className="muted small">No finished tasks yet.</p> : (
            <>
              <LineChart xLabel="task" height={220} series={[
                { name: "actual", color: "var(--primary)", marker: true, points: done.map((h, i) => ({ x: i + 1, y: h.actual as number })) },
                { name: "predicted", color: "var(--ink-3)", dashed: true, marker: true, points: predicted },
              ]} />
              <Legend items={[{ label: "actual score", color: "var(--primary)" }, { label: "Creator's prediction", color: "var(--ink-3)", dashed: true }]} />
              <p className="caption">Creator version v{String(creator?.version ?? 0).padStart(3, "0")}, trained on {creator?.n_experiences ?? 0} tasks. It uses the default team until it has seen 3.</p>
            </>
          )}
        </div>
        <div className="panel">
          <h3>Practice suite: hidden tests passed</h3>
          {!practice ? <p className="muted small">No practice results yet. Run <code>prometheus forge-practice</code>.</p> : (
            <>
              <BarChart signed={false} digits={2} bars={Object.entries(practice.arms).map(([arm, s]) => ({
                label: ARM_LABEL[arm]?.label ?? arm, sublabel: `${s.n} runs`, value: s.mean, err: s.std, color: ARM_LABEL[arm]?.color ?? "var(--ink-3)",
              }))} />
              <p className="caption">Share of hidden tests passed (the team never sees them), mean ± std across {Object.keys(practice.tasks).length} tasks and {practice.seeds.length} seed{practice.seeds.length === 1 ? "" : "s"}.</p>
            </>
          )}
        </div>
      </div>
    </Block>
  );
}

// --------------------------------------------------------------- task page

export function ForgeTaskView({ id }: { id: string }) {
  const src = useSource();
  const [detail, setDetail] = useState<TaskDetail | null | undefined>(undefined);
  const load = useCallback(() => { if (src) src.getTask(id).then(setDetail); }, [src, id]);
  useEffect(load, [load]);
  const active = !!src?.live && (detail?.record.status === "queued" || detail?.record.status === "running");
  usePoll(load, active, 2000);

  if (detail === undefined) return <><PageHead crumbs={[{ label: "Forge", href: href.forge() }, { label: id }]} title={id} /><Loading height={300} /></>;
  if (detail === null) return <><PageHead crumbs={[{ label: "Forge", href: href.forge() }, { label: id }]} title={id} /><Missing title="This task isn't available here." /></>;
  return <TaskBody src={src!} d={detail} onChange={load} />;
}

function TaskBody({ src, d, onChange }: { src: ForgeSource; d: TaskDetail; onChange: () => void }) {
  const r = d.record;
  const events = d.events.length ? d.events : d.board?.log ?? [];
  const groups = groupByRound(events);
  const p = r.parts ?? {};
  const [rating, setRating] = useState<string | null>(null);
  const rate = async (v: 1 | -1) => {
    try {
      await src.rate(r.id, v);
      setRating(v === 1 ? "Thanks: the Creator has learned from your 👍." : "Thanks: the Creator has learned from your 👎.");
      onChange();
    } catch (e) {
      setRating(String((e as Error).message));
    }
  };
  return (
    <>
      <PageHead crumbs={[{ label: "Forge", href: href.forge() }, { label: r.id }]}
        title={<>{r.text.length > 90 ? r.text.slice(0, 88) + "…" : r.text} <StatusPill status={r.status} /></>}
        lede={r.status === "done" ? `Score ${fmt(r.score)} · tests ${p.passed}/${p.total} · ${Math.round(p.seconds ?? 0)} s` : r.status === "failed" ? `Failed: ${r.error ?? "unknown error"}` : "The team is working on it. This page updates by itself."} />

      <div className="grid-3">
        <div className="panel tinted">
          <h3>The team</h3>
          {r.plan ? (
            <>
              <div className="chips">
                {r.plan.roles.map((role) => <span key={role} className="chip static">{role}{r.plan!.model[role] === "large" ? " · large" : ""}</span>)}
              </div>
              <p className="small muted" style={{ marginTop: "var(--space-2)" }}>{r.plan.rounds} review round{r.plan.rounds === 1 ? "" : "s"}{r.plan.debate ? ", plan debated first" : ""}.</p>
            </>
          ) : <p className="muted small">Not chosen yet.</p>}
        </div>
        <div className="panel tinted">
          <h3>The Creator's call</h3>
          <dl className="kv">
            <dt>Why this team</dt><dd>{r.prediction?.reason ?? "-"}</dd>
            <dt>Predicted score</dt><dd className="num">{fmt(r.prediction?.pred_mean ?? null)}</dd>
            <dt>Actual score</dt><dd className="num">{fmt(r.score)}</dd>
            <dt>Creator version</dt><dd className="mono">{r.creator_version ?? "-"}</dd>
          </dl>
        </div>
        <div className="panel tinted">
          <h3>Result</h3>
          <dl className="kv">
            <dt>Runs</dt><dd>{p.runs_ok === undefined ? "-" : p.runs_ok ? "yes" : "no"}</dd>
            <dt>Tests passed</dt><dd className="num">{p.total !== undefined ? `${p.passed}/${p.total}` : "-"}</dd>
            <dt>Open issues</dt><dd className="num">{p.open_issues ?? "-"}</dd>
            <dt>Project</dt><dd className="mono small path">{r.out_dir ?? `forge_home/tasks/${r.id}/project`}</dd>
          </dl>
          {src.live && r.status === "done" && (
            <div className="rate">
              <button className="btn" aria-pressed={r.rating === 1} onClick={() => rate(1)}>👍 Good</button>
              <button className="btn" aria-pressed={r.rating === -1} onClick={() => rate(-1)}>👎 Not good</button>
            </div>
          )}
          {rating && <p className="small" role="status">{rating}</p>}
        </div>
      </div>

      <Block title="How they built it" intro="Every step the children took, in order. Open a step to read exactly what that child wrote.">
        {groups.length === 0 ? <p className="muted small">Nothing yet.</p> : groups.map((g) => (
          <div key={String(g.round)} className="round">
            <h3>{roundLabel(g.round)}</h3>
            <ol className="steps">
              {g.events.map((e, i) => <Step key={i} e={e} />)}
            </ol>
          </div>
        ))}
      </Block>

      {d.board && Object.keys(d.board.files).length > 0 && <Files files={d.board.files} owners={d.board.owners} />}

      {d.board?.tests && (
        <Block title="Final test run" intro={`${d.board.tests.passed} of ${d.board.tests.total} tests passed.`}>
          <pre className="code">{d.board.tests.output || "(no output)"}</pre>
        </Block>
      )}
    </>
  );
}

function Step({ e }: { e: ForgeEvent }) {
  const extra = e.kind === "tests" || e.kind === "final" ? (e.total !== undefined ? ` · tests ${e.passed}/${e.total}` : "")
    : e.issues !== undefined ? ` · ${e.issues} issue${e.issues === 1 ? "" : "s"}` : e.files?.length ? ` · ${e.files.join(", ")}` : "";
  return (
    <li>
      <details>
        <summary><span className="chip static">{e.role}</span> <span>{KIND_LABEL[e.kind] ?? e.kind}</span><span className="muted small">{extra}</span></summary>
        <pre className="code">{e.content || "(empty)"}</pre>
        {e.run_detail && e.kind === "final" && <pre className="code">{e.run_detail}</pre>}
      </details>
    </li>
  );
}

function Files({ files, owners }: { files: Record<string, string>; owners: Record<string, string> }) {
  const names = useMemo(() => Object.keys(files).sort(), [files]);
  const [sel, setSel] = useState(names[0]);
  const current = files[sel] !== undefined ? sel : names[0];
  return (
    <Block title="Files" intro="What the team produced. Pick a file to read it.">
      <div className="files">
        <ul className="plain file-list" role="listbox" aria-label="Files">
          {names.map((n) => (
            <li key={n}>
              <button className="file-btn" role="option" aria-selected={n === current} onClick={() => setSel(n)}>
                <span className="mono">{n}</span> <span className="muted small">{owners[n] ?? ""}</span>
              </button>
            </li>
          ))}
        </ul>
        <pre className="code">{files[current]}</pre>
      </div>
    </Block>
  );
}
